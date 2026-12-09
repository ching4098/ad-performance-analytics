from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent


def avazu_zip() -> None:
    rng = np.random.default_rng(7)
    n = 400
    feats = {
        "feat_1": rng.choice(["a1", "a2", "a3"], n),
        "feat_2": rng.choice(["b1", "b2"], n),
        "feat_3": rng.choice([f"c{i}" for i in range(8)], n),
        "feat_4": rng.choice(["d1", "d2", "d3", "d4"], n),
        "feat_5": rng.choice(["e1", "e2"], n),
        "feat_6": rng.choice([f"f{i}" for i in range(5)], n),
    }
    logit = -1.5 + 1.8 * (feats["feat_1"] == "a1") + 1.2 * (feats["feat_4"] == "d2")
    label = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
    rows = [["label", *feats]] + [[str(label[i]), *(feats[k][i] for k in feats)] for i in range(n)]
    splits = {"train": rows[1:281], "valid": rows[281:321], "test": rows[321:]}
    with zipfile.ZipFile(HERE / "Avazu_x1.zip", "w", zipfile.ZIP_DEFLATED) as zf:
        for name, body in splits.items():
            buf = io.StringIO()
            csv.writer(buf, lineterminator="\n").writerows([rows[0], *body])
            zf.writestr(f"Avazu_x1/{name}.csv", buf.getvalue())


def uplift_csv() -> None:
    rng = np.random.default_rng(11)
    n = 600
    recency = rng.integers(1, 13, n)
    history = np.round(rng.gamma(2.0, 120.0, n), 2)
    mens = rng.integers(0, 2, n)
    womens = 1 - mens
    newbie = rng.integers(0, 2, n)
    channel = rng.choice(["Web", "Phone", "Multichannel"], n)
    zip_code = rng.choice(["Urban", "Surburban", "Rural"], n)
    segment = rng.choice(["Mens E-Mail", "Womens E-Mail", "No E-Mail"], n)
    treated = segment != "No E-Mail"
    base = 0.08 + 0.02 * (history > 300)
    lift = np.where(recency <= 4, 0.30, 0.0)
    visit = (rng.random(n) < base + treated * lift).astype(int)
    conversion = (visit * (rng.random(n) < 0.15)).astype(int)
    spend = np.round(conversion * rng.gamma(2.0, 50.0, n), 2)
    with (HERE / "uplift_hillstrom.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(
            [
                "recency",
                "history",
                "mens",
                "womens",
                "zip_code",
                "newbie",
                "channel",
                "segment",
                "visit",
                "conversion",
                "spend",
            ]
        )
        for i in range(n):
            w.writerow(
                [
                    recency[i],
                    history[i],
                    mens[i],
                    womens[i],
                    zip_code[i],
                    newbie[i],
                    channel[i],
                    segment[i],
                    visit[i],
                    conversion[i],
                    spend[i],
                ]
            )


def exports() -> None:
    meta = (
        '"Reporting starts","Reporting ends","Day","Campaign name","Campaign ID","Ad name",'
        '"Ad ID","Impressions","Clicks (all)","Link clicks","Amount spent (JPY)","Purchases",'
        '"Purchases conversion value","3-second video plays","Video plays at 25%",'
        '"Video plays at 50%","Video plays at 75%","Video plays at 100%"\n'
        '"2024-01-01","2024-01-31","2024-01-15","Winter Sale","120200000001","Video A",'
        '"120200000101","12,345","400","321","45,678","12","98,000","5,000","4,000","3,000",'
        '"2,000","1,000"\n'
        '"2024-01-01","2024-01-31","2024-01-16","Winter Sale","120200000001","Video A",'
        '"120200000101","10,000","300","250","40,000","10","80,000","4,000","3,000","2,000",'
        '"1,500","800"\n'
    )
    (HERE / "meta_export.csv").write_text(meta, encoding="utf-8")

    google = (
        "Campaign report\n"
        "January 15, 2024 - January 16, 2024\n"
        "Day\tCampaign\tCampaign ID\tCurrency code\tImpr.\tClicks\tCost\tConversions\t"
        "Conv. value\tViews\tVideo played to 25%\tVideo played to 100%\n"
        "2024-01-15\tBrand Search\t987654321\tUSD\t1,500\t120\t310.50\t8.00\t1,200.00\t"
        " --\t --\t --\n"
        "2024-01-15\tYouTube Awareness\t987654322\tUSD\t20,000\t150\t500.00\t2.00\t100.00\t"
        "8,000\t50.00%\t25.00%\n"
        "Total: Account\t--\t--\t--\t21,500\t270\t810.50\t10.00\t1,300.00\t8,000\t--\t--\n"
        "Total: Campaigns\t--\t--\t--\t21,500\t270\t810.50\t10.00\t1,300.00\t8,000\t--\t--\n"
    )
    (HERE / "google_ads_export.csv").write_bytes(google.encode("utf-16"))

    tiktok = (
        "By Day,Campaign name,Campaign ID,Ad name,Ad ID,Currency,Cost,Impression,"
        "Clicks (Destination),Conversions,Video views,Video views at 25%,Video views at 50%,"
        "Video views at 75%,Video views at 100%\n"
        '2024-01-15,TT Launch,1780000000001,Hook v1,1780000000101,JPY,"12,000","30,000",'
        '450,20,"9,000","6,000","4,000","2,500","1,200"\n'
    )
    (HERE / "tiktok_export.csv").write_text(tiktok, encoding="utf-8")

    meta_ja = (
        "日,キャンペーン名,広告名,インプレッション,リンクのクリック,消化金額 (JPY),購入\n"
        '2024/01/15,冬セール,動画A,"１２,３４５",321,"45,678",12\n'
        '合計,,,"12,345",321,"45,678",12\n'
    )
    (HERE / "meta_ja_export.csv").write_bytes(meta_ja.encode("cp932"))

    generic_ja = (
        "日,キャンペーン名,インプレッション数,クリック数,費用\n"
        '2024年1月15日,春キャンペーン,"2,000",40,"¥3,500"\n'
        '2024年1月16日,春キャンペーン,"2,500",55,"¥4,000"\n'
    )
    (HERE / "generic_ja_export.csv").write_text(generic_ja, encoding="utf-8-sig")

    meta_cp1252 = (
        "Day,Campaign name,Impressions,Link clicks,Amount spent (EUR),Purchases\n"
        '2024-01-15,Soldes d’été – Café,"12,345",321,"45.50",12\n'
        '2024-01-16,Soldes d’été – Café,"10,000",250,"40.00",10\n'
    )
    (HERE / "meta_cp1252_export.csv").write_bytes(meta_cp1252.encode("cp1252"))

    unmapped_ja = "期間,配信先,表示数,金額\n2024/01/15,春,1000,500\n"
    (HERE / "unmapped_ja_export.csv").write_bytes(unmapped_ja.encode("cp932"))


if __name__ == "__main__":
    avazu_zip()
    uplift_csv()
    exports()
