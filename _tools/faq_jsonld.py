#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""화면 FAQ 섹션 -> FAQPage JSON-LD 동기화.
사용법: python3 _tools/faq_jsonld.py
각 페이지의 <!-- FAQ --> ~ <!-- QUOTE --> 사이 <details>를 읽어 JSON-LD로 만든 뒤,
기존 FAQPage 노드를 교체하거나 @graph 끝에 추가한다. 화면 글과 구조화 데이터가 항상 같다.
"""
import json, re, pathlib, html as htmllib

BASE = pathlib.Path(__file__).resolve().parent.parent

PAGES = {
    "index.html": "https://cheolgeo-kr.github.io/#faq",
    "daejeon.html": "https://cheolgeo-kr.github.io/daejeon.html#faq",
    "chungnam.html": "https://cheolgeo-kr.github.io/chungnam.html#faq",
}

AREA14 = [
    "대전광역시", "세종특별자치시",
    "충청남도 천안시", "충청남도 아산시", "충청남도 서산시", "충청남도 당진시",
    "충청남도 계룡시", "충청남도 예산군", "충청남도 공주시", "충청남도 논산시",
    "충청남도 금산군",
    "충청북도 청주시", "충청북도 진천군", "충청북도 옥천군",
]


def strip_tags(s):
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = htmllib.unescape(s)
    s = s.replace("\u00a0", " ")
    return re.sub(r"[ \t]+", " ", s).strip()


def parse_faq(html):
    start = html.find("<!-- ============ FAQ")
    end = html.find("<!-- ============ QUOTE", start)
    if start < 0 or end < 0:
        raise SystemExit("FAQ 섹션을 찾지 못했습니다")
    block = html[start:end]
    out = []
    for m in re.finditer(r"<details[^>]*>(.*?)</details>", block, re.S):
        body = m.group(1)
        q = re.search(r"<summary[^>]*>(.*?)</summary>", body, re.S)
        a = re.search(r'<div class="a"[^>]*>(.*?)</div>', body, re.S)
        if not q or not a:
            continue
        question = strip_tags(q.group(1))
        question = re.sub(r"^Q\s*", "", question)
        question = re.sub(r"[▼▾]\s*$", "", question).strip()
        answer = strip_tags(a.group(1))
        if question and answer:
            out.append({"@type": "Question", "name": question,
                        "acceptedAnswer": {"@type": "Answer", "text": answer}})
    return out


def rewrite_ld(html, mutate):
    m = re.search(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', html, re.S)
    if not m:
        raise SystemExit("JSON-LD 스크립트를 찾지 못했습니다")
    data = json.loads(m.group(1))
    graph = data.get("@graph")
    if graph is None:
        graph = [data]
    data = {"@context": "https://schema.org", "@graph": graph}
    mutate(graph)
    dumped = json.dumps(data, ensure_ascii=False, indent=2)
    new = '<script type="application/ld+json">\n' + dumped + "\n</script>"
    return html[:m.start()] + new + html[m.end():]


def main():
    for page, faq_id in PAGES.items():
        p = BASE / page
        html = p.read_text(encoding="utf-8")
        qs = parse_faq(html)
        if not qs:
            raise SystemExit(f"{page}: FAQ 항목 0건")

        def mutate(graph, qs=qs, faq_id=faq_id, page=page):
            graph[:] = [n for n in graph if n.get("@type") != "FAQPage"]
            graph.append({"@type": "FAQPage", "@id": faq_id, "mainEntity": qs})
            if page == "index.html":
                for n in graph:
                    if n.get("@type") == "LocalBusiness":
                        n["areaServed"] = AREA14

        html = rewrite_ld(html, mutate)
        p.write_text(html, encoding="utf-8")
        print(f"{page}: FAQ {len(qs)}문항 반영")


if __name__ == "__main__":
    main()
