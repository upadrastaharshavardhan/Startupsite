#!/usr/bin/env python3
"""Server-render the current day's data into links.html, jobs.html, jobs-all.html.

The three pages are client-rendered from JSON, which means anything that does not
run JavaScript (crawlers, link-preview bots, phones with JS off) sees an empty
shell. This script bakes today's rows into the HTML so the static output is
correct on its own. The page JS still runs and redraws the same content, so the
filters keep working.

Usage: python3 render.py <dir-with-json-and-templates> <out-dir>
"""
import html
import json
import re
import sys
from datetime import date, timedelta

SRC = sys.argv[1] if len(sys.argv) > 1 else "/tmp/build"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/tmp/build/out"

MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def short(iso):
    if not iso:
        return ""
    p = iso.split("-")
    if len(p) < 3:
        return iso
    return "%d %s" % (int(p[2]), MON[int(p[1]) - 1])


def long(iso):
    if not iso:
        return ""
    p = iso.split("-")
    if len(p) < 3:
        return iso
    return "%d %s %s" % (int(p[2]), MON[int(p[1]) - 1], p[0])


e = lambda s: html.escape(str(s or ""), quote=True)


def job_card(j, posted_label):
    out = ['<div class="card">']
    out.append("<h2>%s</h2>" % e(j.get("title")))
    out.append('<div class="meta">%s &middot; %s &middot; %s</div>' % (
        e(j.get("company")), e(j.get("location")), e(j.get("roleType"))))
    tags = []
    if j.get("fresher"):
        tags.append('<span class="tag">Fresher</span>')
    if j.get("walkIn"):
        tags.append('<span class="tag">Walk-in</span>')
    tags.append('<span class="tag">%s</span>' % e(j.get("category")))
    tags.append('<span class="tag">%s</span>' % e(posted_label))
    out.append('<div class="tags">%s</div>' % "".join(tags))
    link = j.get("applyLink") or ""
    if re.match(r"^https?://", link):
        out.append('<a class="btn" href="%s" target="_blank" rel="noopener noreferrer nofollow">'
                   'Apply on the company or listing site</a>' % e(link))
    out.append("</div>")
    return "".join(out)


def pick_card(p):
    out = ['<a class="card" href="%s" target="_blank" rel="noopener noreferrer nofollow">'
           % e(p.get("applyLink"))]
    out.append('<div class="co">%s</div>' % e(p.get("company")))
    out.append('<div class="jt">%s</div>' % e(p.get("title")))
    badges = ['<span class="tag%s">%s</span>' % (
        " fresh" if p.get("track") == "fresher" else "",
        "Fresher" if p.get("track") == "fresher" else "Experienced")]
    if p.get("location"):
        badges.append('<span class="mt">%s</span>' % e(p.get("location")))
    out.append('<div class="badges">%s</div>' % "".join(badges))
    if p.get("deadline"):
        out.append('<div class="dl">%s</div>' % e(p.get("deadline")))
    out.append('<div class="go">Apply now</div>')
    out.append("</a>")
    return "".join(out)


def reel_rows(entries):
    out = []
    last = None
    for r in entries:
        if r.get("dateUsed") != last:
            last = r.get("dateUsed")
            out.append('<div class="rday">Reel %s</div>' % e(short(last)))
        bits = []
        if r.get("location"):
            bits.append(e(r.get("location")))
        bits.append("Fresher" if r.get("track") == "fresher" else "Experienced")
        if r.get("dateUsed"):
            bits.append("Reel " + e(short(r.get("dateUsed"))))
        out.append(
            '<a class="rrow" href="%s" target="_blank" rel="noopener noreferrer nofollow">'
            '<span class="rco">%s</span><span class="rt">%s</span>'
            '<span class="rm">%s</span></a>' % (
                e(r.get("applyLink")), e(r.get("company")), e(r.get("title")), " &middot; ".join(bits)))
    return "".join(out)


def sub1(pat, repl, text, name):
    new, n = re.subn(pat, lambda m: repl, text, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("FAILED to replace %s" % name)
    return new


def main():
    links = json.load(open(SRC + "/links.json"))
    reels = json.load(open(SRC + "/reels.json"))
    jobs = json.load(open(SRC + "/jobs.json"))
    allj = json.load(open(SRC + "/jobs-all.json"))

    # ---------- links.html ----------
    h = open(SRC + "/links.html", encoding="utf-8").read()
    picks = links.get("picks") or []
    h = sub1(r'<div class="picks" id="picks">.*?</div>\s*(?=<p class="note" id="note")',
             '<div class="picks" id="picks">' + "".join(pick_card(p) for p in picks) + "</div>\n",
             h, "links picks")
    h = sub1(r'<p class="note" id="note">.*?</p>',
             '<p class="note" id="note">Updated %s</p>' % e(links.get("updated")), h, "links note")
    h = sub1(r'<span id="chk">.*?</span>', '<span id="chk">%s</span>' % e(reels.get("checked")), h, "links chk")
    h = sub1(r'<div id="rlist">.*?</div>\s*(?=<button)',
             '<div id="rlist">' + reel_rows(reels.get("entries") or []) + "</div>\n", h, "links rlist")
    h = sub1(r"<noscript>.*?</noscript>",
             "<noscript><p style=\"text-align:center\">Today's four picks are above and the full reel "
             "list is below. The search box needs JavaScript. The whole board is at "
             "<a href=\"/jobs-all\">nexacoreacademy.in/jobs-all</a>.</p></noscript>", h, "links noscript")
    open(OUT + "/links.html", "w", encoding="utf-8").write(h)

    # ---------- jobs.html ----------
    h = open(SRC + "/jobs.html", encoding="utf-8").read()
    js = jobs.get("jobs") or []
    cards = "".join(job_card(j, "Posted " + short(j.get("datePosted"))) for j in js)
    h = sub1(r'<div id="list">.*?</div>\s*(?=<noscript>)', '<div id="list">' + cards + "</div>\n", h, "jobs list")
    h = sub1(r'<p class="meta" id="cnt">.*?</p>',
             '<p class="meta" id="cnt">%d openings</p>' % len(js), h, "jobs cnt")
    h = sub1(r'<span id="upd">.*?</span>', '<span id="upd">%s</span>' % e(jobs.get("updated")), h, "jobs upd")
    h = sub1(r"<noscript>.*?</noscript>",
             "<noscript><p>Showing all %d openings above. The filter buttons need JavaScript.</p></noscript>" % len(js),
             h, "jobs noscript")
    open(OUT + "/jobs.html", "w", encoding="utf-8").write(h)

    # ---------- jobs-all.html ----------
    h = open(SRC + "/jobs-all.html", encoding="utf-8").read()
    ja = allj.get("jobs") or []
    cards = "".join(job_card(j, "Posted " + short(j.get("datePosted"))) for j in ja)
    h = sub1(r'<div id="list">.*?</div>\s*(?=<noscript>)', '<div id="list">' + cards + "</div>\n", h, "all list")
    h = sub1(r'<p class="meta" id="cnt" style="margin-top:14px">.*?</p>',
             '<p class="meta" id="cnt" style="margin-top:14px">%d openings in this filter</p>' % len(ja),
             h, "all cnt")
    h = sub1(r'<span id="upd">.*?</span>', '<span id="upd">%s</span>' % e(allj.get("updated")), h, "all upd")
    since = ""
    if allj.get("updated"):
        d = date.fromisoformat(allj["updated"]) - timedelta(days=14)
        since = long(d.isoformat())
    h = sub1(r'<span id="since">.*?</span>', '<span id="since">%s</span>' % e(since), h, "all since")
    h = sub1(r"<noscript>.*?</noscript>",
             "<noscript><p>Showing all %d openings above. The filter buttons need JavaScript.</p></noscript>" % len(ja),
             h, "all noscript")
    open(OUT + "/jobs-all.html", "w", encoding="utf-8").write(h)

    # ---------- sitemap.xml ----------
    upd = links.get("updated") or jobs.get("updated") or ""
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
          '<url><loc>https://nexacoreacademy.in/</loc><lastmod>2026-12-08</lastmod></url>',
          '<url><loc>https://nexacoreacademy.in/generative-ai-course</loc><lastmod>2026-12-08</lastmod></url>',
          '<url><loc>https://nexacoreacademy.in/machine-learning-course</loc><lastmod>2026-12-08</lastmod></url>',
          '<url><loc>https://nexacoreacademy.in/full-stack-development-course</loc><lastmod>2026-12-08</lastmod></url>',
          '<url><loc>https://nexacoreacademy.in/automation-testing-course</loc><lastmod>2026-12-08</lastmod></url>',
          '<url><loc>https://nexacoreacademy.in/manual-testing-course</loc><lastmod>2026-12-08</lastmod></url>',
          '<url><loc>https://nexacoreacademy.in/jobs</loc><lastmod>%s</lastmod></url>' % e(jobs.get("updated") or upd),
          '<url><loc>https://nexacoreacademy.in/jobs-all</loc><lastmod>%s</lastmod></url>' % e(allj.get("updated") or upd),
          '<url><loc>https://nexacoreacademy.in/links</loc><lastmod>%s</lastmod></url>' % e(upd),
          '</urlset>', '']
    open(OUT + "/sitemap.xml", "w", encoding="utf-8").write("\n".join(sm))

    print("links picks=%d reels=%d | jobs=%d | all=%d" % (len(picks), len(reels.get("entries") or []), len(js), len(ja)))


if __name__ == "__main__":
    main()
