"""Styles embedded in each offline report. No external fonts or stylesheets."""

BASE = """
:root {
  color-scheme:light;
  --navy:#182e49;
  --wine:#79283c;
  --muted:#565960;
  --rule:#c9cacf;
  --sans:Arial, sans-serif;
}
body {margin:0; background:white; color:#222; font:18px/1.48 "Times New Roman", Times, serif}
main {max-width:1120px; margin:auto; padding:clamp(16px,3vw,40px) clamp(14px,4vw,52px) 4rem}
h1,h2,h3 {line-height:1.16; color:var(--navy); text-wrap:balance; break-after:avoid}
h1 {font-size:clamp(1.75rem,3.4vw,2.6rem); margin:.55em 0 .2em}
h2 {font-size:1.7rem; margin:1.6em 0 .35em}
h3 {font-size:1.3rem; margin:1.45em 0 .4em; color:var(--wine)}
p {margin:.6em 0; overflow-wrap:anywhere}
a,summary {color:var(--wine); text-underline-offset:.18em; text-decoration-thickness:1px; overflow-wrap:anywhere}
a:hover,summary:hover {color:var(--navy)}
:focus-visible {outline:2px solid var(--navy); outline-offset:2px}
summary {cursor:pointer}
details {margin:.75em 0}
nav,.muted,figcaption,footer {font:normal .875rem/1.5 var(--sans); color:var(--muted)}
nav {display:flex; flex-wrap:wrap; gap:.45em 1.45em; padding-bottom:.75em; border-bottom:1px solid var(--navy)}
nav[hidden] {display:none}
nav a {color:var(--navy)}
.note {color:var(--muted); font-size:1.03rem; font-style:italic}
button,select {font:normal .94rem/1.4 var(--sans); color:var(--navy); background:white;
  max-width:100%; padding:.35em .6em; border:1px solid #8e9096; cursor:pointer}
button:hover,button[aria-pressed=true] {color:var(--wine); border-color:currentColor}
button[aria-pressed=true] {font-weight:bold}
button:disabled {color:var(--muted); border-color:var(--rule); cursor:default}
.table-wrap {overflow:auto}
table {width:100%; border-spacing:0; font:normal .9375rem/1.4 var(--sans); font-variant-numeric:tabular-nums;
  border-bottom:1px solid var(--navy)}
th,td {text-align:left; padding:.55em .7em; vertical-align:top}
thead th {color:var(--navy); vertical-align:bottom; border-top:1.5px solid; border-bottom:1px solid}
tbody tr+tr>* {border-top:1px solid var(--rule)}
tbody tr:hover>* {background:#f5f5f5}
.numbers tr>:not(:first-child) {text-align:right}
.numbers tr>:first-child {min-width:10em}
@media print {
  main {max-width:none; padding:0}
  body {font-size:11pt}
  nav,button,a[href="#top"] {display:none}
  a {color:inherit; text-decoration:none}
  .table-wrap {overflow:visible}
  table {font-size:9pt; overflow-wrap:anywhere}
  th,td {padding:3pt}
  tr,figure {break-inside:avoid}
  thead {display:table-header-group}
}
"""

OVERVIEW = BASE + """
header {text-align:center}
header h1 {font-size:clamp(2rem,4vw,3rem); margin-bottom:.12em}
header p {margin:.25em 0}
header .note {margin:1em auto; max-width:88ch}
.languages {justify-content:flex-end; border-bottom:3px double var(--wine)}
.languages a {text-decoration:none}
.languages a[aria-current],.languages a:hover {color:var(--wine); text-decoration:underline}
.languages a[aria-current] {font-weight:bold}
.contents {justify-content:center; padding:.8em 0; border-top:1px solid var(--navy)}
#top {counter-reset:chapter}
#top>section>h2 {counter-increment:chapter}
#top>section>h2::before {content:counter(chapter,upper-roman) ". "; color:var(--wine); font-weight:normal}
.scope {margin:.2em 0; color:var(--muted); font-style:italic}
.totals {font-size:1.15rem; margin:.5em 0}
.totals strong {color:var(--navy)}
.table-wrap+p.muted {text-align:right; margin:.3em 0}
#udc td {overflow-wrap:anywhere}
#udc td:last-child {min-width:17em}
figure {margin:2em 0}
img {max-width:100%; height:auto; display:block; margin:auto}
figcaption {text-align:center; margin-top:.6em}
footer {margin-top:3rem; border-top:3px double var(--wine)}
footer h2 {font-family:"Times New Roman", Times, serif; margin-top:1em}
@media print {
  #udc td:last-child {min-width:0}
  #top>section+section {break-before:page}
}
"""

TOPICS = BASE + """
main {max-width:1440px}
h1+p {color:var(--muted); font-style:italic; margin-top:0}
.table-wrap {max-height:74vh}
table {font-size:.875rem}
th,td {background:white; text-align:right; padding:.6em}
thead th {position:sticky; top:0; z-index:2}
th:first-child {position:sticky; left:0; text-align:left; min-width:clamp(10em,22vw,20em)}
thead th:first-child {z-index:3}
tbody th {font-weight:normal; color:var(--navy)}
td:nth-child(2),.other>* {font-weight:bold}
tr.other>* {border-top:1px solid var(--navy)}
.subcategory th,tr.other ~ tr.category th {padding-left:2em; font-style:italic}
.subcategory th {color:var(--muted)}
.subcategory>* {border-top:1px dotted var(--rule)}
.udc,.basis {text-align:left; min-width:6em}
.basis {min-width:12em}
.basis details {margin:0}
.basis ul {padding-left:1em; margin:.5em 0}
.basis li {margin:.5em 0; overflow-wrap:anywhere}
.case-count {display:inline-block; min-width:2ch}
tr:target>* {background:#f7f1f3}
@media(max-width:540px) {
  th:first-child {min-width:8em; max-width:38vw; overflow-wrap:anywhere}
  .subcategory th,tr.other ~ tr.category th {padding-left:1em}
}
@media print {
  @page {size:landscape; margin:12mm}
  main,.table-wrap {max-width:none; max-height:none}
  table {font-size:8pt}
  thead th,th:first-child {position:static}
  th:first-child {min-width:0; width:17%}
  .basis,.udc {min-width:0; width:9%}
  th,td {padding:2pt}
}
"""

CASES = BASE + """
td:nth-child(2) {white-space:nowrap; color:var(--navy); font-weight:bold}
td:nth-child(3) {min-width:7em; white-space:pre-line}
td:last-child {min-width:14em; font:1.1rem/1.35 "Times New Roman", Times, serif}
#pagination {margin-top:1em}
@media print {td:last-child {font-size:10pt; min-width:0}}
"""

PLACES = BASE + """
td {overflow-wrap:anywhere}
td:nth-child(2) {width:50%; font:1.1rem/1.35 "Times New Roman", Times, serif}
@media screen {table {min-width:640px}}
@media print {td:nth-child(2) {font-size:10pt}}
"""
