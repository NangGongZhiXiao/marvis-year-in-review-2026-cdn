from html import escape
from pathlib import Path
import secrets
def write_report(source,target):
 md=source.read_bytes()
 parser=Path(__file__).with_name('marked.umd.js').read_text(encoding='utf8')
 nonce=secrets.token_hex(16)
 page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-NONCE'; base-uri 'none'; form-action 'none'">
<title>我电脑里的 2026 · Marvis</title>
<style>
body{max-width:46em;margin:auto;padding:1.5em;line-height:1.65;overflow-wrap:anywhere}table{display:block;overflow:auto;border-collapse:collapse}th,td{border:1px solid #bbb;padding:.4em}pre{white-space:pre-wrap}
</style><main><pre id="source">SOURCE</pre></main>
<script nonce="NONCE">PARSER
</script><script nonce="NONCE">
const raw=document.querySelector('#source').textContent;
const enc=v=>v.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
marked.use({renderer:{html(t){return enc(t.text)},image(t){return enc(t.text||'')},link(t){return enc(t.text||'')}}});
document.querySelector('main').innerHTML=marked.parse(raw,{breaks:true});
</script></html>""".replace('NONCE',nonce).replace('PARSER',parser).replace('SOURCE',escape(md.decode('utf-8-sig')),1)
 with (target/'我电脑里的2026.html').open('xb') as f:f.write(page.encode('utf8'))
