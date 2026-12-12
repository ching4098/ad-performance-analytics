use adperf_client::contract::{
    EnvelopeBriefPayload, EnvelopeCampaignPayload, EnvelopeCapabilitiesPayload,
    EnvelopeChangesPayload, EnvelopeComputing, EnvelopeEmpty, EnvelopeFailed, EnvelopeHomePayload,
    EnvelopeSay, EnvelopeSegmentsPayload, EnvelopeStaleAnswer, EnvelopeTrackRecordPayload,
    EnvelopeUploadsPayload, StaleAnswerAnswer,
};
use adperf_client::contract::{
    EnvelopeDecisionAnswer, EnvelopeJob, EnvelopeUploadPreview, Job, JobState,
};
use adperf_client::service::{CallError, Reply};
use serde::de::DeserializeOwned;

use crate::model::Load;
use crate::sheet::Decided;

pub fn classify<T: DeserializeOwned>(
    reply: Reply,
    stale: fn(StaleAnswerAnswer) -> Option<T>,
) -> Load<T> {
    let state = reply.body["data"]["state"].as_str().map(str::to_owned);
    if reply.status >= 400 && state.as_deref() != Some("failed") {
        return match serde_json::from_value::<EnvelopeSay>(reply.body) {
            Ok(envelope) => Load::Refused(envelope.data),
            Err(error) => Load::Broken(format!("the service answered {}: {error}", reply.status)),
        };
    }
    let parsed = match state.as_deref() {
        Some("computing") => from::<EnvelopeComputing, T>(reply, |e| Load::Computing(e.data.job)),
        Some("failed") => from::<EnvelopeFailed, T>(reply, |e| Load::Failed {
            job: e.data.job,
            say: e.data.say,
        }),
        Some("empty") => from::<EnvelopeEmpty, T>(reply, |e| Load::Empty(e.data.reason)),
        Some("stale") => match serde_json::from_value::<EnvelopeStaleAnswer>(reply.body) {
            Ok(envelope) => match stale(envelope.data.answer) {
                Some(answer) => Ok(Load::Stale {
                    answer,
                    job: envelope.data.job,
                }),
                None => Err("the old answer is not the one this screen reads".to_owned()),
            },
            Err(error) => Err(error.to_string()),
        },
        _ => serde_json::from_value::<T>(reply.body)
            .map(Load::Ready)
            .map_err(|error| error.to_string()),
    };
    parsed.unwrap_or_else(Load::Broken)
}

fn from<E: DeserializeOwned, T>(reply: Reply, build: fn(E) -> Load<T>) -> Result<Load<T>, String> {
    serde_json::from_value::<E>(reply.body)
        .map(build)
        .map_err(|error| error.to_string())
}

pub fn failed_call<T>(error: CallError) -> Load<T> {
    Load::Broken(match error {
        CallError::NotRunning => "the service is not running".to_owned(),
        CallError::Unreachable { detail, .. } => format!("could not reach the service: {detail}"),
        CallError::Unreadable { detail } => {
            format!("could not read the service's answer: {detail}")
        }
    })
}

pub fn home(reply: Reply) -> Load<EnvelopeHomePayload> {
    classify(reply, |answer| match answer {
        StaleAnswerAnswer::HomePayload(home) => Some(home),
        _ => None,
    })
}

pub fn brief(reply: Reply) -> Load<EnvelopeBriefPayload> {
    classify(reply, |answer| match answer {
        StaleAnswerAnswer::BriefPayload(brief) => Some(brief),
        _ => None,
    })
}

pub fn changes(reply: Reply) -> Load<EnvelopeChangesPayload> {
    classify(reply, |answer| match answer {
        StaleAnswerAnswer::ChangesPayload(changes) => Some(changes),
        _ => None,
    })
}

pub fn campaign(reply: Reply) -> Load<EnvelopeCampaignPayload> {
    classify(reply, |answer| match answer {
        StaleAnswerAnswer::CampaignPayload(campaign) => Some(campaign),
        _ => None,
    })
}

pub fn segments(reply: Reply) -> Load<EnvelopeSegmentsPayload> {
    classify(reply, |answer| match answer {
        StaleAnswerAnswer::SegmentsPayload(segments) => Some(segments),
        _ => None,
    })
}

pub fn record(reply: Reply) -> Load<EnvelopeTrackRecordPayload> {
    classify(reply, |answer| match answer {
        StaleAnswerAnswer::TrackRecordPayload(record) => Some(record),
        _ => None,
    })
}

pub fn data(reply: Reply) -> Load<EnvelopeCapabilitiesPayload> {
    classify(reply, |answer| match answer {
        StaleAnswerAnswer::CapabilitiesPayload(data) => Some(data),
        _ => None,
    })
}

pub fn uploads(reply: Reply) -> Load<EnvelopeUploadsPayload> {
    classify(reply, |_| None)
}

fn refusal<T>(reply: Reply) -> Load<T> {
    match serde_json::from_value::<EnvelopeSay>(reply.body) {
        Ok(envelope) => Load::Refused(envelope.data),
        Err(error) => Load::Broken(format!("the service answered {}: {error}", reply.status)),
    }
}

pub fn upload_preview(reply: Reply) -> Load<EnvelopeUploadPreview> {
    if reply.status >= 400 {
        return refusal(reply);
    }
    serde_json::from_value::<EnvelopeUploadPreview>(reply.body)
        .map(Load::Ready)
        .unwrap_or_else(|error| Load::Broken(error.to_string()))
}

pub fn job(reply: Reply) -> Load<Job> {
    if reply.status >= 400 {
        return refusal(reply);
    }
    match serde_json::from_value::<EnvelopeJob>(reply.body) {
        Ok(envelope) => match envelope.data.state {
            JobState::Queued | JobState::Running => Load::Computing(envelope.data),
            JobState::Done => Load::Ready(envelope.data),
            JobState::Failed => Load::Failed {
                say: envelope.data.say.clone(),
                job: envelope.data,
            },
        },
        Err(error) => Load::Broken(error.to_string()),
    }
}

pub fn decision(reply: Reply) -> Decided {
    match reply.status {
        200 => match serde_json::from_value::<EnvelopeDecisionAnswer>(reply.body) {
            Ok(envelope) => Decided::Recorded(envelope.data),
            Err(error) => Decided::Broken(error.to_string()),
        },
        202 => match job(reply) {
            Load::Broken(text) => Decided::Broken(text),
            Load::Refused(say) | Load::Failed { say, .. } => Decided::Refused(say),
            Load::Computing(job) | Load::Ready(job) => Decided::Queued(job),
            _ => Decided::Broken("the service answered something unexpected".to_owned()),
        },
        _ => match refusal::<Job>(reply) {
            Load::Refused(say) => Decided::Refused(say),
            Load::Broken(text) => Decided::Broken(text),
            _ => Decided::Broken("the service answered something unexpected".to_owned()),
        },
    }
}
