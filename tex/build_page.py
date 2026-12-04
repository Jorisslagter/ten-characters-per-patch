#!/usr/bin/env python3
"""Wrap the pandoc HTML (build_html.py) into the artifact page: header band with the findings, then the paper body."""
import re, subprocess, sys, os, base64
D = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[1]
tmp = out + '.pandoc.html'
subprocess.run([sys.executable, os.path.join(D, 'build_html.py'), tmp], check=True, stdout=subprocess.DEVNULL)
h = open(tmp, encoding='utf-8').read()
body = re.search(r'<body[^>]*>(.*)</body>', h, re.S).group(1)
body = re.sub(r'<header[^>]*>.*?</header>', '', body, flags=re.S)           # pandoc title block
body = body.replace('<figure>', '<figure class="fig">')
body = re.sub(r'(<table.*?</table>)', r'<div class="scroll">\1</div>', body, flags=re.S)
toc_old = re.search(r'<nav id="TOC"[^>]*>.*?</nav>', body, re.S)
body = body.replace(toc_old.group(0), '') if toc_old else body
cls = {'h2': '', 'h3': ' class="s"'}
toc = '<ul>' + ''.join('<li' + cls[t] + '><a href="#' + i + '">' + x + '</a></li>' for t, i, x in re.findall(r'<(h[23]) id="([^"]+)">(.*?)</h[23]>', body)) + '</ul>'
body = body.replace('<figure class="fig"><img', '<figure class="fig"><img loading="eager"')
fig = base64.b64encode(open(os.path.join(D, '..', 'exp', 'fig', 'f3_density.png'), 'rb').read()).decode()
post = base64.b64encode(open(os.path.join(D, '..', 'exp', 'fig', 'f6_post.png'), 'rb').read()).decode()
# split abstract (first paragraph) from the rest; the abstract is the first div.abstract or the paragraph that starts with Abstract.
abs_m = re.search(r'<p>(?:<span[^>]*>.*?</span>)?\s*<strong>Abstract\.</strong>(.*?)</p>', body, re.S)
abstract = re.sub(r'<strong>Keywords:</strong>.*', '', abs_m.group(1).strip(), flags=re.S) if abs_m else ''
if abs_m: body = body.replace(abs_m.group(0), '')
css = '''/* VOICE work: a scientific article to read
   IDEA a journal plate: title page, then the article
   PICTURE the density figure, the article's main finding
   COLOUR white paper, ink, carmine for the one thing that matters, prussian for links
   TYPE Literata display and text, system serif fallback
   LAYOUT laptop: title and finding left, figure right; phone: title, figure, text */
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#0f1217);--ink:light-dark(#10131a,#e6e7ea);--mut:light-dark(#565b66,#a3a8b3);--rule:light-dark(#d9dce2,#2b313b);--car:light-dark(#b8122b,#ff7a86);--link:light-dark(#0b4f8a,#8cc0f5);--plate:#ffffff}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 Literata,"Iowan Old Style",Georgia,serif;overflow-x:clip}
.wrap{max-width:1120px;margin:0 auto;padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px))}
.top{border-bottom:3px solid var(--car);padding-block:clamp(28px,5vw,60px)}
.top .wrap{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,.95fr);gap:clamp(20px,4vw,56px);align-items:center}
h1.title{font-size:clamp(30px,4.2vw,50px);line-height:1.06;letter-spacing:-.02em;margin:0 0 14px;font-weight:600}
.by a{color:var(--link)}.by{color:var(--mut);margin:0 0 18px;font-size:15px}
.finding{font-size:clamp(17px,1.6vw,20px);line-height:1.45;margin:0 0 18px}
.keys{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:0;border-top:1px solid var(--rule);padding-top:14px}
.keys div{min-width:0}
.keys b{display:block;font-size:clamp(22px,2.6vw,30px);line-height:1.1;font-weight:600;color:var(--car);white-space:nowrap}
.keys span{font-size:13px;color:var(--mut);line-height:1.35;display:block;margin-top:4px}
.plate{background:var(--plate);border:1px solid var(--rule);padding:12px;margin:0}
.plate img{display:block;width:100%;height:auto}
.plate figcaption{font-size:14px;color:#333;line-height:1.4;padding-top:8px}
main{padding-block:28px 60px}
.article{max-width:800px;margin:0 auto}
.abstract{border-top:1px solid var(--rule);border-bottom:1px solid var(--rule);padding:14px 0;margin:0 0 28px;font-size:16px;line-height:1.55}
/*h*/.article h2{font-size:26px;line-height:1.2;margin:42px 0 10px;font-weight:600;letter-spacing:-.01em}
.article h3{font-size:20px;line-height:1.25;margin:28px 0 8px;font-weight:600}
.article p,.article li{margin:0 0 12px}
.article a{color:var(--link)}
.article code{font:13.5px/1.4 ui-monospace,Menlo,monospace;overflow-wrap:anywhere}
.article .fig{margin:24px 0;background:var(--plate);border:1px solid var(--rule);padding:12px}
.article .fig img{display:block;width:100%;height:auto;margin-inline:auto}
.article .fig figcaption,.article caption{font-size:14px;line-height:1.45;color:#333;text-align:left;padding-top:8px;caption-side:top}
.article caption{color:var(--mut)}
.scroll{overflow-x:auto;margin:18px 0;border-top:1px solid var(--rule);border-bottom:1px solid var(--rule)}
table{border-collapse:collapse;font-size:14px;line-height:1.35;font-variant-numeric:tabular-nums}
th,td{padding:6px 10px 6px 0;text-align:left;vertical-align:top}
thead th{border-bottom:1px solid var(--rule);font-weight:600}
tbody tr+tr td{border-top:1px solid color-mix(in srgb,var(--rule) 60%,transparent)}
.toc{margin:0 0 26px;font-size:15px;columns:2;column-gap:32px}
.toc ul{margin:0;padding-left:18px}.toc li{margin:0 0 4px;break-inside:avoid}.toc li.s{margin-left:18px;font-size:14px}.toc a{color:var(--link);text-decoration:none}
#refs{font-size:14.5px}#refs .csl-entry{margin:0 0 8px;overflow-wrap:anywhere}
math{font-size:1.02em}
@media(max-width:760px){.top .wrap{grid-template-columns:1fr}.toc{columns:1}body{font-size:16px}}
@media(max-width:480px){.keys{grid-template-columns:1fr 1fr}}
@media print{.top{border-bottom-color:#000}}'''
page = f'''<title>Ten Characters per Patch</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,400;7..72,600&display=swap" rel="stylesheet">
<style>
{css}
</style>
<header class="top"><div class="wrap">
<div>
<h1 class="title">Ten Characters per Patch: Cost, Exact Recall and Errors When Claude Reads Its Context as Images</h1>
<p class="by">Joris Slagter. Preprint, not peer reviewed, 1 December 2026. The experiments, analysis and text were produced by Claude models; the same family is the subject. <a href="paper-en.pdf">PDF version</a></p>
<p class="finding">One current Claude model (Opus 5.5) reads hashes from pages of rendered text, at ten characters per 28-px patch, within two points of plain text, robustly to the design effects observed in this study (up to 2.5); two others do so only if items are treated as independent. A fourth does not. The text costs 4.4× the document tokens on logs.</p>
<div class="keys"><div><b>4.4×</b><span>document tokens of text against page on logs (2.4 to 4.9× on prose, code and JSON)</span></div><div><b>0 / 480</b><span>wrong hashes for Opus 5.5 on pages; upper bound of the error difference 0.6 points</span></div><div><b>0 / 600</b><span>hashes read from stacked colour layers (two models)</span></div></div>
</div>
<figure class="plate"><img alt="Hash items read exactly right against characters per patch, four Claude models" src="data:image/png;base64,{fig}"><figcaption>Accuracy is not a smooth function of density: with the default renderer, two models read worse at 12 than at 14 characters per patch; one collapses. Error bars are Clopper-Pearson 95% intervals on items.</figcaption></figure>
</div></header>
<main class="wrap"><div class="article">
<div class="abstract"><b>Abstract.</b> {abstract}</div>
<nav class="toc" aria-label="Contents">{re.sub(r'<nav[^>]*>|</nav>', '', toc)}</nav>
{body}
</div></main>
'''
open(out, 'w', encoding='utf-8').write(page); os.remove(tmp)
print(out, len(page))
