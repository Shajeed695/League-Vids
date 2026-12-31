"""Local, source-linked join review and editorial checks. Never trims footage."""

import time
from html import escape

import cv2
import numpy as np
from pipeline import read, record, write
from planner import reset_skip, speech_windows
from regions import observations


def opening_html(info):
    zero = info["game_zero"]
    minutes, seconds = divmod(round(abs(zero)), 60)
    clock = f"{minutes:02}:{seconds:02}"
    if zero > 0:
        clock += " before game start"
    score = info["score"] or "unavailable"
    if info["score_time"] is not None:
        score += f" at {info['score_time']:g}s"
    status = "confirmed" if info["confirmed"] else "uncertain"
    if info["confirmed_at"] is not None:
        status += f" at {info['confirmed_at']:g}s after {info['attempts']} readings"
    title = "Late recording start" if info["late"] else "Recording start"
    html = [
        f"<h3>{title}</h3><p>Estimated game time {clock} · {escape(info['state'])} · "
        f"Initial KDA {escape(score)} ({status}). {escape(info['reason'])}</p>"
    ]
    if info["evidence"]:
        result = "Retained" if info.get("retained") else "Check cuts"
        html.append(
            f"<p>{result} · opening evidence through {info['protect_until']:g}s "
            f"({escape(', '.join(info['evidence']))}).</p>"
        )
    if info["review"]:
        a, b = info["review"]
        html.append(
            f'<p class="high"><button onclick="jump({a})">Review opening {a:g}–{b:g}s</button>'
            " Check action, commentary and the first reset. Initial totals cannot date a play.</p>"
        )
    return "".join(html)


def classify(left, right, shot, events, words, windows):
    flags = []
    near = [e for e in events if left - 3 <= e[0] < right + 3]
    for t, k, _ in near:
        if left <= t < right and k not in (
            "recall",
            "respawn",
            "cs",
            "Q",
            "W",
            "E",
            "routine_R",
            "feed",
        ):
            flags.append(f"Skipped {k} at {t:.2f}")
        elif (
            k in ("damage", "kill", "assist", "death")
            and min(abs(t - left), abs(t - right)) < 3
        ):
            flags.append("Combat near cut")
    if any(w["start"] < edge < w["end"] for w in words for edge in (left, right)):
        flags.append("Cut through word")
    if any(a + 0.009 < edge < b - 0.009 for a, b in windows for edge in (left, right)):
        flags.append("Check speech padding or continuation")
    if shot.get("transition") and not reset_skip(left, right, events):
        flags.append("Transition without confirmed reset")
    if right < left:
        flags.append("Overlapping or reordered footage")
    return flags, near


def sheet(cap, path, left, right):
    times = [
        left - 3,
        left - 1,
        left - 0.5,
        *np.linspace(left, max(left, right - 0.5), 6),
        right,
        right + 1,
        right + 3,
    ]
    frames = []
    for t in times:
        i = max(0, min(round(t * 2), int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) - 1))
        cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, img = cap.read()
        if not ok:
            raise ValueError(f"Missing overview frame {i}")
        cv2.putText(img, f"{i / 2:.1f}s", (6, 20), 0, 0.55, (0, 255, 255), 2)
        frames.append(img)
    if not cv2.imwrite(
        str(path), np.vstack([np.hstack(frames[i : i + 3]) for i in range(0, 12, 3)])
    ):
        raise OSError(path)


def package(
    src,
    out,
    shots,
    events,
    speech,
    samples,
    rows,
    choices,
    sound,
    manual=False,
    *,
    analysis=None,
    config=None,
):
    start = time.perf_counter()
    analysis = analysis or out
    samples = observations(samples)
    words = read(analysis / "words.json", [])
    if config is None:
        config = read(analysis / "settings.json", {})
    windows = speech_windows(speech)
    cap = cv2.VideoCapture(str(analysis / "scan.avi"))
    elapsed = 0
    joins = []
    notes = []
    retries = read(analysis / "retries.json", [])
    if retries:
        notes.append(
            f"Second pass reviewed {len(retries)} passages and used {sum(r['accepted'] for r in retries)} alternatives. Compare retries.json when unsure."
        )
    for edge in (shots[0]["frames"][0] / 60, shots[-1]["frames"][1] / 60):
        if any(a + 0.009 < edge < b - 0.009 for a, b in windows):
            notes.append(f"Check opening or ending speech at {edge:.2f}s")
    if config.get("mix"):
        notes.append(
            "Stem mix active. Transcript describes original mic. Check mutes and mic bridges against the export."
        )
    if not words:
        notes.append("No words detected. Check microphone and track assignment.")
    if read(analysis / "speech_track.json", 1) == 1:
        notes.append(
            "Mixed or primary track used for transcription. Verify mic by ear."
        )
    if not sound and any(s["item"] for s in shots):
        notes.append("Missing shop.wav")
    if manual:
        notes.append(
            "Manual CSV overrides automatic gameplay protection and keep/skip ranges."
        )
    for row in choices:
        notes.append(f"{row['action']} {row['start']}–{row['end']} • {row['reason']}")
    for t, k, _ in events:
        if k not in (
            "respawn",
            "recall",
            "cs",
            "Q",
            "W",
            "E",
            "routine_R",
            "feed",
        ) and not any(a <= round(t * 60) < b for a, b in (s["frames"] for s in shots)):
            notes.append(f"Skipped {k} at {t:.2f}s")
    for index, (prior, shot) in enumerate(zip(shots, shots[1:]), 1):
        left = prior["frames"][1] / 60
        right = shot["frames"][0] / 60
        elapsed += prior["frames"][1] - prior["frames"][0]
        flags, near = classify(left, right, shot, events, words, windows)

        def snapshot(i):
            i = max(0, min(i, len(samples) - 1))
            return dict(hp=samples[i].health, inventory=sorted(rows[i]))

        before, after = snapshot(round(left * 2) - 1), snapshot(round(right * 2))
        item = shot["item"]
        if item and (
            item["id"] in before["inventory"] or item["id"] not in after["inventory"]
        ):
            flags.append("Verify visible or repeated purchase")
        if item and shot["frames"][1] - shot["frames"][0] < 98:
            flags.append("Shortened pop-up")
        if before["hp"] is None or after["hp"] is None:
            flags.append("Unreadable health at cut. Check both sides.")
        elif abs(before["hp"] - after["hp"]) > 0.2 and not shot["reset"]:
            flags.append("Large unexplained health change")
        context = [
            (a, b, text) for a, b, text in speech if a < right + 5 and b > left - 5
        ]
        priority = (
            "high"
            if flags
            else (
                "medium"
                if context or near or item or before["inventory"] != after["inventory"]
                else "low"
            )
        )
        reason = "optional footage outside budget"
        if any(
            c["action"] == "skip" and c["start"] < right and c["end"] > left
            for c in choices
        ):
            reason = "explicit skip"
        if any(a < right and b > left for a, b in config.get("skip", [])):
            reason = "explicit skip"
        if manual:
            reason = "manual CSV"
        name = f"join-{index:03}.jpg"
        sheet(cap, out / name, left, right)
        joins.append(
            dict(
                join=index,
                edit=round(elapsed / 60, 3),
                left=left,
                right=right,
                priority=priority,
                flags=flags,
                events=near,
                reason=reason,
                reset=shot["reset"],
                item=item,
                context=context,
                before=before,
                after=after,
                sheet=name,
            )
        )
    cap.release()
    write(out / "joins.json", dict(notes=notes, joins=joins))
    html = [
        '<!doctype html><meta charset="utf-8"><title>Join review</title>',
        "<style>body{background:#15191e;color:#eee;font:16px system-ui;max-width:960px;margin:auto;padding:1em}video{width:100%;max-height:38vh;position:sticky;top:0;background:black}img{width:100%}button{margin:.4em;padding:.6em}.high{color:#ffae88}.medium{color:#ffdf88}.low{color:#90dfba}</style>",
        f"<h1>{escape(analysis.name)} · Join review</h1>",
        f'<video id="player" controls preload="metadata" src="{escape(src.resolve().as_uri())}"></video>',
        '<script>function jump(t){let v=document.getElementById("player");v.currentTime=t;v.play()}</script>',
        "<p>Source seconds. Rows show outgoing, skipped, skipped and incoming frames. Check every gap in motion. Metadata cannot prove a play is complete.</p>",
    ]
    html.extend(f"<p>{escape(n)}</p>" for n in notes)
    profile = read(out / "calibration.json", {})
    report = read(out / "audit.json", {})
    if profile:
        html.append("<h2>Match calibration</h2>")
        if profile.get("opening"):
            html.append(opening_html(profile["opening"]))
        if profile.get("sheet"):
            html.append('<img src="calibration.jpg" alt="Three HUD samples">')
        html.append(
            f"<p>Confirm champion, R, D/F slots, HUD, patch and tracks · {escape(str({k: v for k, v in profile.items() if k not in ('checks', 'opening')}))}</p>"
        )
        html.extend(f'<p class="high">{escape(n)}</p>' for n in profile["checks"])
    if report:
        html.append(
            f"<details><summary>Cut audit · {len(report['issues'])} checks · {report['duration']}s · {report['duration_review']} review</summary>"
        )
        html.append(
            "<p>Edit time points to the next join for omitted footage. Check original audio for every cue.</p>"
        )
        for a, b, k, reason in report["cues"]:
            html.append(
                f'<p><button onclick="jump({a})">{escape(k)}</button> {a}–{b}s · {escape(reason)}</p>'
            )
        for r in report["issues"]:
            html.append(
                f'<p><button onclick="jump({max(0, r["start"] - 2)})">{escape(r["kind"])}</button> {r["start"]}–{r["end"]}s · edit {r["edit"]}s · {escape(r["detail"])}</p>'
            )
        html.append("</details>")
    prompts = read(out / "pacing.json", [])
    html.append(
        f"<details><summary>{len(prompts)} pacing and listening checks (advisory)</summary>"
    )
    for p in prompts:
        location = "omitted" if p["edit"] is None else f"edit {p['edit']:.2f}s"
        html.append(
            f'<p><button onclick="jump({max(0, p["start"] - 2)})">{escape(p["kind"])}</button> {p["start"]:.2f} to {p["end"]:.2f}s ({location}) {escape(p["detail"])}</p>'
        )
    html.append("</details>")
    for index, shot in enumerate(shots):
        if shot.get("gold_check"):
            html.append(
                f"<p>Join {index} gold check · {escape(shot['gold_check'])}</p>"
            )
    for j in sorted(
        joins, key=lambda j: ("high", "medium", "low").index(j["priority"])
    ):
        left, right = j["left"], j["right"]
        html.append(
            f'<h2 class="{j["priority"]}">{j["priority"].upper()} · Join {j["join"]} at edit {j["edit"]}s</h2>'
        )
        html.append(
            f"<p>{left:.2f}–{right:.2f}s · {j['reason']} · {escape(str(j['reset'] or 'straight cut'))} · {escape(str(j['item'] or ''))}</p>"
        )
        for label, t in [
            ("Before", left - 5),
            ("Skipped", left),
            ("Return", right - 2),
        ]:
            html.append(f'<button onclick="jump({max(0, t)})">{label}</button>')
        html.append(
            f'<p>{escape(" / ".join(j["flags"]))}</p><img loading="lazy" src="{j["sheet"]}">'
        )
        html.append(f"<p>{escape(str(j['before']))} → {escape(str(j['after']))}</p>")
        html.extend(f"<p>{a:.2f}s · {escape(text)}</p>" for a, b, text in j["context"])
        html.extend(
            f"<p>{t:.2f}s · {escape(k)} {escape(str(detail))}</p>"
            for t, k, detail in j["events"]
        )
    html.append(
        "<footer><p>League Vids is not endorsed by Riot Games "
        "and does not reflect the views or opinions of Riot Games or anyone officially involved in "
        "producing or managing Riot Games properties. Riot Games and all "
        "associated properties are trademarks or registered trademarks of Riot Games, Inc.</p></footer>"
    )
    (out / "Review.html").write_text("\n".join(html), encoding="utf8")
    record(
        analysis,
        "review",
        start,
        speech_warnings=sum(
            any("speech" in f or "word" in f for f in j["flags"]) for j in joins
        ),
        events=len(events),
        skipped_events=sum(note.startswith("Skipped ") for note in notes),
        retries=len(retries),
        review_bytes=sum((out / j["sheet"]).stat().st_size for j in joins),
        joins=len(joins),
        high=sum(j["priority"] == "high" for j in joins),
        skipped_seconds=sum(j["right"] - j["left"] for j in joins),
        decisions=len(choices),
    )
