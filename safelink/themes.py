"""Site themes. Calm is the default look; the "Festive vibes?" button in the top bar switches to Christmas, New Year or
Sankranthi. The choice is kept in a cookie so the server renders the right page (Christmas also swaps the home page for
the snow-globe design in festive.py)."""

from __future__ import annotations

from urllib.parse import quote

from . import art, festive

THEMES = ("calm", "xmas", "newyear", "sankranthi")
COOKIE = "sl_theme"
NAMES = {"calm": "Festive vibes?", "xmas": "Christmas", "newyear": "New Year", "sankranthi": "Sankranthi"}
THEME_COLOR = {"calm": "#0a0b0f", "xmas": "#0F3D2E", "newyear": "#0A1030", "sankranthi": "#FFD9A6"}


def pick(value: str | None) -> str:
    return value if value in THEMES else "calm"


def _uri(svg: str) -> str:
    return 'url("data:image/svg+xml,' + quote(svg) + '")'


# mango-leaf and marigold toranam, a muggulu band, and a small muggulu corner
THOR = _uri('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="24"><path d="M0 3H64" stroke="#7A4A1E" stroke-width="1.5"/>'
            '<circle cx="16" cy="7" r="5.2" fill="#F29A1F"/><circle cx="16" cy="7" r="2.2" fill="#C2410C"/>'
            '<path d="M48 3 C56 8 55 18 48 23 C41 18 40 8 48 3Z" fill="#3C8D4F"/><path d="M48 4V22" stroke="#2B6A39" stroke-width="1"/></svg>')
MUGGU = _uri('<svg xmlns="http://www.w3.org/2000/svg" width="96" height="56"><rect width="96" height="56" fill="#9E3B22"/>'
             '<g fill="#FFF6E6">' + "".join(f'<circle cx="{24 + x * 24}" cy="{12 + y * 16}" r="2"/>' for x in range(3) for y in range(3)) + '</g>'
             '<g fill="none" stroke="#FFF6E6" stroke-width="1.6"><path d="M48 4 L68 28 L48 52 L28 28 Z" stroke-linejoin="round"/>'
             '<path d="M48 14 q12 14 0 28 q-12 -14 0 -28M34 28 q14 -12 28 0 q-14 12 -28 0"/>'
             '<path d="M0 28 q12 -16 24 0 q-12 16 -24 0M96 28 q-12 -16 -24 0 q12 16 24 0"/></g></svg>')
MUGCORNER = _uri('<svg xmlns="http://www.w3.org/2000/svg" width="60" height="60"><g fill="#B03A22" opacity=".28">'
                 + "".join(f'<circle cx="{12 + x * 18}" cy="{12 + y * 18}" r="1.8"/>' for x in range(3) for y in range(3)) +
                 '</g><g fill="none" stroke="#B03A22" stroke-opacity=".3" stroke-width="1.3"><path d="M30 6 L54 30 L30 54 L6 30 Z"/>'
                 '<circle cx="30" cy="30" r="9"/></g></svg>')

KCOL = ["#E2505C", "#F2A31B", "#2BA6A0", "#7B4FC9", "#E8743B", "#3C8D4F"]


def kite(i: int, letter: str = "") -> str:
    """A two-tone Sankranthi kite with a tail; `letter` is drawn in the middle."""
    a, b = KCOL[i % 6], KCOL[(i + 2) % 6]
    t = (f'<text x="35" y="49" text-anchor="middle" font-family="Inter" font-weight="800" font-size="17" fill="#fff">{letter}</text>'
         if letter else "")
    return (f'<svg viewBox="0 0 70 150" width="70" height="150" class="kt" aria-hidden="true"><path d="M35 2 L68 42 L35 92 Z" fill="{a}"/>'
            f'<path d="M35 2 L2 42 L35 92 Z" fill="{b}"/><path d="M35 2V92M2 42H68" stroke="#3a2414" stroke-opacity=".45" stroke-width="1.4"/>{t}'
            f'<path d="M35 92 q8 10 0 18 q-8 8 0 16 q8 8 0 16" fill="none" stroke="#3a2414" stroke-opacity=".5" stroke-width="1.2"/>'
            f'<path d="M30 108l5 3 5-3-5 4zM30 126l5 3 5-3-5 4z" fill="{a}"/></svg>')


SPARK = ('<svg viewBox="0 0 20 20" width="15" height="15" aria-hidden="true"><path d="M10 1l2.2 6.3L18.5 9.5l-6.3 2.2L10 18l-2.2-6.3'
         'L1.5 9.5l6.3-2.2z" fill="currentColor"/></svg>')


def picker(theme: str) -> str:
    opts = [("calm", "Calm", "The everyday look"), ("xmas", "Christmas", "Snow, lights and Pip the owl"),
            ("newyear", "New Year", "Fireworks and a countdown"), ("sankranthi", "Sankranthi", "Kites, muggulu and pongal")]
    items = "".join(f'<button type="button" data-t="{k}"{" class=on" if k == theme else ""}><i class="sw sw-{k}"></i>'
                    f'<span><b>{n}</b><small>{d}</small></span></button>' for k, n, d in opts)
    return (f'<div class="vibes"><button type="button" class="vbtn" id="vbtn" aria-haspopup="true" aria-expanded="false" '
            f'title="Change the look">{SPARK}<span id="vlabel">{NAMES[theme]}</span></button>'
            f'<div class="vmenu" id="vmenu" hidden>{items}</div></div>')


NY_SCENE = ('<div class="sc sc-newyear"><svg class="nybig" viewBox="0 0 1440 720" preserveAspectRatio="xMidYMin slice">'
            '<text x="1262" y="320" text-anchor="end" font-family="Instrument Serif" font-size="230" fill="none" stroke="#E8C77A" '
            'stroke-opacity=".22" stroke-width="1.5">2027</text>'
            + "".join(f'<circle cx="{(i * 211) % 1440}" cy="{40 + (i * 97) % 600}" r="{1 + (i % 3) * .7:.1f}" fill="#F6E3AE" '
                      f'class="twk twk{i % 3}" opacity=".7"/>' for i in range(40))
            + '</svg><canvas id="fw"></canvas></div>')

SK_SCENE = ('<div class="sc sc-sankranthi"><div class="thor"></div>'
            '<svg class="sky" viewBox="0 0 1440 720" preserveAspectRatio="xMidYMin slice">'
            '<circle cx="1180" cy="170" r="150" fill="#FFB347" opacity=".18"/><circle cx="1180" cy="170" r="62" fill="#FFC46B"/>'
            '<circle cx="1180" cy="170" r="48" fill="#FFD48A"/>'
            '<g fill="#fff" opacity=".7"><ellipse cx="260" cy="150" rx="70" ry="16"/><ellipse cx="300" cy="138" rx="40" ry="16"/>'
            '<ellipse cx="900" cy="96" rx="60" ry="12"/><ellipse cx="930" cy="86" rx="30" ry="12"/></g>'
            '<g fill="none" stroke="#7A4A1E" stroke-opacity=".35" stroke-width="1.2"><path d="M1065 262 Q 1120 520 1460 660"/>'
            '<path d="M1310 334 Q 1350 520 1460 570"/><path d="M927 187 Q 960 470 1120 740"/><path d="M178 226 Q 150 420 120 760"/></g>'
            f'<g class="kfly k1" transform="translate(1030 170)">{kite(0)}</g>'
            f'<g class="kfly k2" transform="translate(1282 260) scale(.8)">{kite(3)}</g>'
            f'<g class="kfly k3" transform="translate(905 130) scale(.62)">{kite(1)}</g>'
            f'<g class="kfly k4" transform="translate(160 180) scale(.5)">{kite(2)}</g></svg></div>')


def scene(theme: str, home: bool = False) -> str:
    """The decorative layer behind the top of the page. The Christmas home page brings its own scene."""
    inner = {"xmas": "" if home else f'<div class="sc sc-xmas">{festive.SCENE}</div>',
             "newyear": NY_SCENE, "sankranthi": SK_SCENE}.get(theme, "")
    return f'<div class="tscene" aria-hidden="true">{inner}</div>' if inner else ""


def pip_html() -> str:
    """Pip the owl, who peeks in once (calm look only) and offers this season's festive look."""
    return ('<div class="pip" id="pip" hidden><div class="bub" role="dialog" aria-labelledby="pipT"><b id="pipT">Psst, festive vibes?</b>'
            '<span id="pipMsg">I can dress SafeLink up for Christmas. Your checks work the same.</span><div class="row">'
            '<button type="button" class="go" id="pipGo">Try Christmas</button><button type="button" class="no" id="pipNo">Maybe later</button>'
            f'</div></div><button type="button" class="owl-w" id="pipOwl" aria-label="Change the look">{art.owl()}</button></div>')


def greet(theme: str) -> str:
    if theme == "newyear":
        return '<p class="greet g-newyear"><span id="nycount">2027 is almost here</span></p>'
    if theme == "sankranthi":
        return '<p class="greet g-sankranthi"><span lang="te">సంక్రాంతి శుభాకాంక్షలు</span> Happy Sankranthi from SafeLink</p>'
    if theme == "xmas":
        return '<p class="greet g-xmas">Merry Christmas from SafeLink and Pip</p>'
    return ""


CSS = r"""
/* ================= themes: picker ================= */
.vibes{position:relative}
.vbtn{display:inline-flex;align-items:center;gap:7px;background:transparent;border:1px solid var(--line2);color:var(--gold2);
border-radius:999px;padding:7px 13px;font:inherit;font-size:.84rem;font-weight:600;cursor:pointer;white-space:nowrap;transition:border-color .2s,background .2s}
.vbtn:hover,.vbtn[aria-expanded=true]{border-color:var(--gold);background:rgba(217,178,111,.08)}
.vbtn svg{color:var(--gold)}
.vmenu{position:absolute;right:0;top:calc(100% + 10px);width:270px;background:var(--panel);border:1px solid var(--line2);border-radius:16px;padding:6px;
box-shadow:0 24px 60px rgba(0,0,0,.45);z-index:40}
.vmenu[hidden]{display:none}
.vmenu button{display:flex;align-items:center;gap:12px;width:100%;background:none;border:0;border-radius:11px;padding:10px;color:var(--ink);font:inherit;text-align:left;cursor:pointer}
.vmenu button:hover,.vmenu button:focus-visible{background:rgba(127,127,127,.12)}
.vmenu button.on{background:rgba(217,178,111,.16)}
.vmenu b{display:block;font-size:.92rem}.vmenu small{display:block;color:var(--mute);font-size:.78rem}
.sw{flex:0 0 34px;height:34px;border-radius:10px;border:1px solid rgba(255,255,255,.18)}
.sw-calm{background:linear-gradient(135deg,#0a0b0f 50%,#d9b26f 50%)}
.sw-xmas{background:radial-gradient(circle at 30% 30%,#fff 0 2px,transparent 3px),radial-gradient(circle at 70% 60%,#fff 0 2px,transparent 3px),linear-gradient(135deg,#0F3D2E 55%,#C8323F 55%)}
.sw-newyear{background:radial-gradient(circle at 50% 45%,#F6E3AE 0 3px,transparent 4px),conic-gradient(from 0deg,#FF7AA8,#E8C77A,#7FB8F2,#FF7AA8);box-shadow:inset 0 0 0 8px #0A1030}
.sw-sankranthi{background:linear-gradient(135deg,#FFD7A1 0 50%,#2BA6A0 50%);clip-path:polygon(50% 0,100% 45%,50% 100%,0 45%);border:0;border-radius:0}
.greet{margin:14px 0 0;font-weight:600;color:var(--gold2)}
.greet [lang=te]{font-family:'Noto Sans Telugu',sans-serif;font-weight:400;margin-right:8px}
.tscene{position:absolute;left:50%;top:0;width:100vw;height:960px;transform:translateX(-50%);pointer-events:none;overflow:hidden;z-index:0;
-webkit-mask:linear-gradient(#000 72%,transparent);mask:linear-gradient(#000 72%,transparent)}
.sc{position:absolute;inset:0}
html:not([data-theme=calm]) .wrap{position:relative}
html:not([data-theme=calm]) .wrap>*:not(.tscene):not(.scene):not(nav){position:relative;z-index:2}
html:not([data-theme=calm]) nav{z-index:30}
#tsnow{position:fixed;inset:0;pointer-events:none;z-index:1}

/* card palette used by the feedback wall (calm) */
:root{--card-bg:#F3EBDA;--card-back:#FBF5E8;--card-ink:#2B2418;--card-mute:#7A6447;--card-line:rgba(122,90,46,.12);
--stripe:repeating-linear-gradient(135deg,#C8323F 0 12px,#F3EBDA 12px 20px,#2D55B4 20px 32px,#F3EBDA 32px 40px);
--c0:#C8323F;--c1:#1F7A43;--c2:#2F6FA8;--c3:#B98A2E;--c4:#6B2E8C;--c5:#B4572A}

/* ================= Christmas ================= */
html[data-theme=xmas]{--bg:#0F3D2E;--bg2:#0B2E23;--panel:#134434;--line:rgba(255,244,224,.10);--line2:rgba(255,244,224,.2);
--ink:#FFF4E0;--mute:#DCD0B6;--dim:#AFA58D;--gold:#D9B26F;--gold2:#F0D9A8;
--stripe:repeating-linear-gradient(135deg,#C8323F 0 10px,#F6EFE0 10px 18px,#1F7A43 18px 28px,#F6EFE0 28px 36px);
--c0:#C8323F;--c1:#1F7A43;--c2:#B8913F;--c3:#A8282F;--c4:#2C7A57;--c5:#C8323F}
html[data-theme=xmas] body{background:radial-gradient(900px 520px at 78% 160px,rgba(217,178,111,.16),transparent 70%),radial-gradient(900px 600px at 0 0,rgba(200,50,63,.14),transparent 70%),linear-gradient(var(--bg) 0,var(--bg) 820px,var(--bg2) 1600px)}
html[data-theme=xmas] nav{background:linear-gradient(rgba(15,61,46,.92) 60%,transparent)}
html[data-theme=xmas] .sc-xmas .scene{top:-10px;height:900px}
html[data-theme=xmas] .sc-xmas .floaters{display:none}

/* ================= New Year ================= */
html[data-theme=newyear]{--bg:#0A1030;--bg2:#070B22;--panel:#111A42;--line:rgba(232,199,122,.13);--line2:rgba(232,199,122,.26);
--ink:#F5F2FB;--mute:#B8B3D3;--dim:#8C87AA;--gold:#E8C77A;--gold2:#F6E3AE;
--card-bg:#141C48;--card-back:#1A2456;--card-ink:#F5F2FB;--card-mute:#B8B3D3;--card-line:rgba(232,199,122,.08);--flip:#F6E3AE;--ok-stamp:#2BA67A;
--stripe:linear-gradient(90deg,#B8913F,#F6E3AE 25%,#C9A24E 50%,#F6E3AE 75%,#B8913F);
--c0:#C9A24E;--c1:#FF7AA8;--c2:#6FA8F2;--c3:#C9A24E;--c4:#A37BF0;--c5:#FF9F68}
html[data-theme=newyear] body{background:radial-gradient(900px 520px at 15% 0,rgba(140,90,220,.22),transparent 70%),radial-gradient(800px 500px at 85% 60px,rgba(232,199,122,.15),transparent 70%),var(--bg)}
html[data-theme=newyear] nav{background:linear-gradient(rgba(10,16,48,.94) 60%,transparent)}
.nybig{position:absolute;inset:0;width:100%;height:760px}
.sc-newyear canvas{position:absolute;inset:0;width:100%;height:100%}
.twk{animation:twk 3.2s ease-in-out infinite}.twk1{animation-delay:1s}.twk2{animation-delay:2s}
@keyframes twk{50%{opacity:.2}}
html[data-theme=newyear] .greet{display:inline-block;padding:7px 14px;border:1px solid var(--line2);border-radius:999px}

/* ================= Sankranthi ================= */
html[data-theme=sankranthi]{--bg:#FFF4E2;--bg2:#FBE8C8;--panel:#FFFBF3;--line:rgba(110,60,20,.14);--line2:rgba(110,60,20,.26);
--ink:#2B1A0E;--mute:#6E5640;--dim:#9A8068;--gold:#C9561A;--gold2:#A8361F;
--card-bg:#FFFBF2;--card-back:#FFF3DE;--card-ink:#3A2414;--card-mute:#8A5A36;--card-line:rgba(176,58,34,.08);--flip:#A8361F;--ok-stamp:#2F7A40;
--stripe:%THOR%;--stripe-size:64px 24px;
--c0:#E2505C;--c1:#E8901B;--c2:#2BA6A0;--c3:#7B4FC9;--c4:#D2691E;--c5:#3C8D4F}
html[data-theme=sankranthi] body{background:radial-gradient(700px 420px at 82% 120px,rgba(255,190,90,.35),transparent 70%),linear-gradient(180deg,#FFD9A6 0,#FFE9CC 420px,var(--bg) 900px)}
html[data-theme=sankranthi] body:before{opacity:.02}
html[data-theme=sankranthi] nav{background:linear-gradient(rgba(255,217,166,.95) 60%,transparent)}
.sc-sankranthi .sky{position:absolute;inset:0;width:100%;height:760px}
.thor{position:absolute;left:0;right:0;top:66px;height:24px;background:%THOR% repeat-x;opacity:.95}
html[data-theme=sankranthi] .navlinks a.cta{color:#FFF4E2;background:#2B1A0E}
html[data-theme=sankranthi] .vmenu{box-shadow:0 24px 60px rgba(110,60,20,.25)}
html[data-theme=sankranthi] .sw{border-color:rgba(0,0,0,.12)}
.kfly{transform-box:fill-box;transform-origin:50% 0;animation:kfly 6s ease-in-out infinite}.k2{animation-delay:-2s}.k3{animation-delay:-4s}.k4{animation-delay:-1s}
@keyframes kfly{0%,100%{translate:0 0;rotate:-3deg}50%{translate:10px -14px;rotate:4deg}}


/* ================= nudges ================= */
.newpill{display:inline-flex;align-items:center;gap:10px;margin:0 0 14px;padding:5px 12px 5px 5px;border:1px solid var(--line2);border-radius:999px;
color:var(--ink)!important;font-size:.86rem;text-decoration:none!important;background:rgba(217,178,111,.06);transition:border-color .2s}
.newpill:hover{border-color:var(--gold)}
.newpill .np-tag{background:var(--gold);color:#16120a;font-weight:800;font-size:.72rem;padding:3px 9px;border-radius:999px;white-space:nowrap}
.newpill .np-go{color:var(--gold2);font-weight:600;display:inline-flex;align-items:center;gap:4px;white-space:nowrap}
.newpill .np-short{display:none}
html[data-theme=sankranthi] .newpill .np-tag{color:#FFF4E2}
.pnudge{display:flex;align-items:center;gap:16px;margin:18px 0 0;padding:14px 16px;border:1px dashed var(--line2);border-radius:14px;
color:var(--ink)!important;text-decoration:none!important;transition:border-color .2s}
.pnudge:hover{border-color:var(--gold)}
.pn-cards{position:relative;flex:0 0 64px;height:46px}
.pn-cards i{position:absolute;left:8px;top:6px;width:48px;height:34px;border-radius:3px;background:#F3EBDA;box-shadow:0 4px 10px rgba(0,0,0,.35)}
.pn-cards i:before{content:"";position:absolute;left:0;right:0;top:0;height:4px;border-radius:3px 3px 0 0;
background:repeating-linear-gradient(135deg,#C8323F 0 5px,#F3EBDA 5px 8px,#2D55B4 8px 13px,#F3EBDA 13px 16px)}
.pn-cards i:nth-child(1){transform:rotate(-12deg) translate(-6px,2px)}.pn-cards i:nth-child(2){transform:rotate(6deg) translate(6px,-2px)}
.pn-cards i:nth-child(3){transform:rotate(-2deg)}.pn-cards i:nth-child(3):after{content:"";position:absolute;right:5px;top:8px;width:9px;height:11px;background:#1F7A43}
.pnudge b{display:block}.pnudge small{color:var(--mute)}.pnudge .go{margin-left:auto;color:var(--gold2);font-weight:600;font-size:.9rem;white-space:nowrap}
.pip{position:fixed;right:22px;bottom:0;z-index:50;display:flex;align-items:flex-end;gap:10px;transform:translateY(115%);
transition:transform .65s cubic-bezier(.2,1.25,.4,1)}
.pip.on{transform:none}.pip[hidden]{display:none}
.pip .owl-w{width:124px;transform:translateY(8%);background:none;border:0;padding:0;cursor:pointer;filter:drop-shadow(0 10px 20px rgba(0,0,0,.4))}
.pip .owl-w svg{width:100%;height:auto;display:block}
.pip .bub{margin-bottom:86px;width:270px;background:#FFF8EA;color:#2B1B12;border-radius:18px 18px 4px 18px;padding:14px 16px;
box-shadow:0 18px 40px rgba(0,0,0,.45);font-size:.88rem;line-height:1.4}
.pip .bub b{display:block;font-family:var(--serif);font-weight:400;font-size:1.3rem;line-height:1.1;margin-bottom:4px}
.pip .row{display:flex;gap:8px;margin-top:10px}
.pip .row button{white-space:nowrap;font:inherit;font-size:.8rem;font-weight:700;border-radius:999px;padding:7px 12px;cursor:pointer;border:0}
.pip .row .go{background:#C8323F;color:#fff}.pip .row .no{background:transparent;color:#7A6447;border:1px solid rgba(122,90,46,.3)}
.pip button:focus-visible{outline:3px solid #D9B26F;outline-offset:2px}
@media (max-width:860px){.newpill .np-long{display:none}.newpill .np-short{display:inline}.pnudge{flex-wrap:wrap}.pnudge .go{margin-left:80px}
.pip{right:8px}.pip .owl-w{width:92px}.pip .bub{width:206px;margin-bottom:64px;padding:12px 13px;font-size:.84rem}.pip .row button{padding:7px 9px;font-size:.76rem}}
@media (prefers-reduced-motion:reduce){.pip{transition:none}}
@media (max-width:860px){.vbtn span{display:none}.vbtn{padding:8px}.vmenu{right:-60px}}
@media (prefers-reduced-motion:reduce){.kfly,.twk{animation:none!important}#tsnow,.sc-newyear canvas{display:none!important}}
""".replace("%THOR%", THOR)

SNOW_CANVAS = '<canvas id="tsnow" aria-hidden="true"></canvas>'

JS = r"""<script>
(function(){
const H=document.documentElement,t=H.dataset.theme||'calm',btn=document.getElementById('vbtn'),menu=document.getElementById('vmenu');
const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
const go=x=>{document.cookie='sl_theme='+x+';path=/;max-age=31536000;samesite=lax';location.reload()};
if(btn&&menu){
  const close=()=>{menu.hidden=true;btn.setAttribute('aria-expanded','false')};
  btn.addEventListener('click',e=>{e.stopPropagation();const o=menu.hidden;menu.hidden=!o;btn.setAttribute('aria-expanded',String(o));if(o)(menu.querySelector('button.on')||menu.querySelector('button')).focus()});
  menu.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;e.stopPropagation();const x=b.dataset.t;if(x===t){close();return}go(x)});
  document.addEventListener('click',()=>{if(!menu.hidden)close()});
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!menu.hidden){close();btn.focus()}});
}
/* the postcard strip under every result on the home page */
const out=document.getElementById('out'),tp=document.getElementById('pstrip');
if(out&&tp)new MutationObserver(()=>{const a=out.querySelector('.result .actions');if(a&&!out.querySelector('.pnudge'))a.insertAdjacentHTML('afterend',tp.innerHTML)}).observe(out,{childList:true});
/* Pip offers this season's look once, in the calm look only */
const pip=document.getElementById('pip');
if(pip&&t==='calm'){let seen=false,st={n:0,at:0};
  // "Maybe later" snoozes Pip for a day, up to 3 times; trying a theme stops it for good.
  try{const v=localStorage.getItem('sl-pip');if(v==='1')st={n:9,at:0};else if(v)st=JSON.parse(v)}catch(e){}
  seen=st.n>=3||Date.now()<st.at;
  const d=new Date(),m=d.getMonth()+1,day=d.getDate();
  const pt=(m===12&&day<=26)?'xmas':((m===12&&day>=27)||(m===1&&day<=7))?'newyear':(m===1&&day<=18)?'sankranthi':null;
  if(!seen&&pt){const NM={xmas:'Christmas',newyear:'New Year',sankranthi:'Sankranthi'};
    document.getElementById('pipMsg').textContent='I can dress SafeLink up for '+NM[pt]+'. Your checks work the same.';
    document.getElementById('pipGo').textContent='Try '+NM[pt];
    const hide=()=>{pip.classList.remove('on');setTimeout(()=>{pip.hidden=true},500)};
    const later=()=>{try{localStorage.setItem('sl-pip',JSON.stringify({n:st.n+1,at:Date.now()+864e5}))}catch(e){}hide()};
    const done=()=>{try{localStorage.setItem('sl-pip','1')}catch(e){}hide()};
    const timer=setTimeout(()=>{if(document.querySelector('#topprog.on,#pin.on'))return;pip.hidden=false;requestAnimationFrame(()=>requestAnimationFrame(()=>pip.classList.add('on')))},6000);
    document.getElementById('pipGo').onclick=()=>{done();go(pt)};
    document.getElementById('pipNo').onclick=later;
    document.getElementById('pipOwl').onclick=e=>{e.stopPropagation();done();if(btn)btn.click()};
    const f=document.getElementById('f');if(f)f.addEventListener('submit',()=>{clearTimeout(timer);if(!pip.hidden)hide()});
  }}
const nc=document.getElementById('nycount');
if(nc){const now=new Date(),ny=new Date(now.getFullYear()+1,0,1),d=Math.ceil((ny-now)/864e5);
  nc.textContent=(now.getMonth()===0&&now.getDate()<8)?'Happy New Year from SafeLink':(d>1?ny.getFullYear()+' is '+d+' days away':ny.getFullYear()+' is a day away')}
if(still)return;
const sc=document.getElementById('tsnow');
if(t==='xmas'&&sc&&!document.getElementById('snowfall')){const x=sc.getContext('2d');let F=[];
  const size=()=>{sc.width=innerWidth;sc.height=innerHeight;F=Array.from({length:Math.round(innerWidth/12)},()=>({x:Math.random()*sc.width,y:Math.random()*sc.height,r:1+Math.random()*2.2,s:.4+Math.random()*1,w:Math.random()*6}))};
  size();addEventListener('resize',size);
  (function loop(){x.clearRect(0,0,sc.width,sc.height);x.fillStyle='rgba(255,255,255,.8)';
    for(const f of F){f.y+=f.s;f.w+=.01;f.x+=Math.sin(f.w)*.4;if(f.y>sc.height){f.y=-4;f.x=Math.random()*sc.width}x.beginPath();x.arc(f.x,f.y,f.r,0,7);x.fill()}
    requestAnimationFrame(loop)})()}
const fc=document.getElementById('fw');
if(t==='newyear'&&fc){const x=fc.getContext('2d'),C=['#F6E3AE','#E8C77A','#FF7AA8','#7FB8F2','#A37BF0','#FF9F68'];let P=[],last=0;
  const size=()=>{fc.width=fc.offsetWidth;fc.height=fc.offsetHeight};size();addEventListener('resize',size);
  const burst=()=>{const X=fc.width*(.06+Math.random()*.88),Y=fc.height*(.08+Math.random()*.35),c=C[Math.random()*C.length|0];
    for(let i=0;i<46;i++){const a=i/46*6.283,v=1.6+Math.random()*2.2;P.push({x:X,y:Y,vx:Math.cos(a)*v,vy:Math.sin(a)*v,l:1,c})}};
  (function loop(ts){x.globalCompositeOperation='destination-out';x.fillStyle='rgba(0,0,0,.18)';x.fillRect(0,0,fc.width,fc.height);
    x.globalCompositeOperation='lighter';if(ts-last>900&&!document.hidden){burst();last=ts}
    P=P.filter(p=>p.l>0);for(const p of P){p.x+=p.vx;p.y+=p.vy;p.vy+=.035;p.vx*=.985;p.l-=.012;x.globalAlpha=Math.max(p.l,0);x.fillStyle=p.c;x.fillRect(p.x,p.y,2.2,2.2)}
    x.globalAlpha=1;requestAnimationFrame(loop)})(0)}
})();
</script>"""
