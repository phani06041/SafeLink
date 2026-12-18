"""Festive SafeLink home page (design B4: warm Christmas night, Instrument Serif + Inter, the site's gold).

Pieces: a night scene with fairy lights, Indian paper star lanterns, snowy pines and parallax layers; a sealed
snow globe that shakes while a link is being checked and shows the real Luxor screenshot inside; Pip the snow owl
who reacts to the verdict; a gift tag that drops with the verdict; India's most wanted scammers with live counts.
"""

from __future__ import annotations

from . import art

# ---------------------------------------------------------------- scene art

def _pine(x: int, y: int, s: float, lights: bool = True) -> str:
    tiers = [(30, -150, -112), (44, -128, -84), (58, -100, -50), (72, -68, -12)]
    g = [f'<g transform="translate({x} {y}) scale({s})"><rect x="-7" y="-14" width="14" height="20" rx="2" fill="#5A3A1E"/>']
    for i, (w, top, bot) in enumerate(tiers):
        g.append(f'<path d="M0 {top} L{w} {bot} Q{w*0.5} {bot+9} 0 {bot+3} Q{-w*0.5} {bot+9} {-w} {bot} Z" '
                 f'fill="{"#1F5A41" if i % 2 else "#1A4C37"}"/>')
        k = 0.42
        g.append(f'<path d="M0 {top} L{w*k} {top+(bot-top)*k} Q{w*0.2} {top+(bot-top)*0.36} 0 {top+(bot-top)*0.46} '
                 f'Q{-w*0.2} {top+(bot-top)*0.36} {-w*k} {top+(bot-top)*k} Z" fill="#F4F8FA" opacity=".92"/>')
    if lights:
        pts = [(-6, -126), (8, -108), (-18, -94), (22, -82), (-30, -62), (2, -70), (30, -52), (-44, -30), (-14, -34), (18, -22), (48, -20)]
        cols = ["#FFE08A", "#FF8A80", "#9BE7C4"]
        g += [f'<circle class="tw tw{i%3}" cx="{px}" cy="{py}" r="2.6" fill="{cols[i%3]}"/>' for i, (px, py) in enumerate(pts)]
        g.append('<path d="M0 -168l4.5 10 11 1.2-8.2 7.4 2.4 10.8-9.7-5.6-9.7 5.6 2.4-10.8-8.2-7.4 11-1.2z" fill="#D9B26F"/>')
    g.append("</g>")
    return "".join(g)


def _bulbs() -> str:
    """Fairy lights hanging along a wire across the top of the scene."""
    cols = ["#F2C86B", "#E2505C", "#7FD9A8", "#7FB8F2"]
    out = ['<path d="M-20 18 Q 180 70 360 30 T 720 32 T 1080 30 T 1460 24" fill="none" stroke="#21543F" stroke-width="2.2"/>']
    import math
    for i in range(30):
        x = -10 + i * 50
        # follow the wire roughly: a few sagging arcs
        seg = (x + 20) % 360
        y = 22 + 26 * math.sin(math.pi * seg / 360) + 6
        c = cols[i % 4]
        out.append(f'<g class="bulb b{i%5}" transform="translate({x:.0f} {y:.0f}) rotate({(-12 + (i*7) % 24)})">'
                   f'<rect x="-3" y="-6" width="6" height="6" rx="1" fill="#3B4A40"/>'
                   f'<ellipse cx="0" cy="6" rx="6" ry="9" fill="{c}" style="--c:{c}"/></g>')
    return "".join(out)


SCENE = f"""<div class="scene" aria-hidden="true">
<svg class="plx plx-far" viewBox="0 0 1440 860" preserveAspectRatio="xMidYMin slice">
 <circle cx="1170" cy="150" r="120" fill="#F7E7B4" opacity=".07"/><circle cx="1170" cy="150" r="44" fill="#F7E7C4"/>
 <circle cx="1155" cy="140" r="9" fill="#E9D7A6" opacity=".6"/><circle cx="1185" cy="165" r="6" fill="#E9D7A6" opacity=".6"/>
 {''.join(f'<circle class="tw tw{i%3}" cx="{(i*157)%1440}" cy="{60+(i*83)%420}" r="{1+(i%3)*0.6}" fill="#fff" opacity=".8"/>' for i in range(46))}
</svg>
<svg class="plx plx-mid" viewBox="0 0 1440 860" preserveAspectRatio="xMidYMax slice">
 <path d="M0 640 Q 240 560 480 610 T 960 590 T 1440 600 V860 H0z" fill="#0C3326"/>
 {_pine(110, 640, .6, False)}{_pine(190, 628, .45, False)}{_pine(1250, 610, .55, False)}{_pine(1330, 622, .42, False)}{_pine(760, 600, .38, False)}
</svg>
<svg class="plx plx-near" viewBox="0 0 1440 860" preserveAspectRatio="xMidYMax slice">
 <path d="M0 760 Q 300 690 700 735 T 1440 715 V860 H0z" fill="#DDEBEF" fill-opacity=".13"/>
 <path d="M0 760 Q 300 690 700 735 T 1440 715" fill="none" stroke="#fff" stroke-width="3" opacity=".28"/>
 {_pine(60, 790, 1.15)}{_pine(1380, 770, 1.25)}{_pine(1290, 800, .8)}
 <g transform="translate(150 772)"><rect width="34" height="26" rx="3" fill="#C8323F"/><path d="M17 0v26M0 12h34" stroke="#D9B26F" stroke-width="4"/>
 <rect x="40" y="8" width="26" height="18" rx="3" fill="#D9B26F"/><path d="M53 8v18" stroke="#C8323F" stroke-width="4"/></g>
</svg>
<svg class="lights" viewBox="0 0 1440 90" preserveAspectRatio="xMidYMin slice">{_bulbs()}</svg>
<div class="lantern l1"><svg viewBox="0 0 100 170"><path d="M50 0v26" stroke="#D9B26F" stroke-width="1.5"/>
 <path d="M50 26l12 26 28 3-21 19 6 28-25-15-25 15 6-28-21-19 28-3z" fill="#E2505C" stroke="#F2C86B" stroke-width="2.5" stroke-linejoin="round"/>
 <circle cx="50" cy="70" r="11" fill="#FFE7A8" opacity=".9"/><path d="M38 102l-4 50M50 104v58M62 102l4 50" stroke="#F2C86B" stroke-width="2.5" stroke-linecap="round"/></svg></div>
<div class="lantern l2"><svg viewBox="0 0 100 170"><path d="M50 0v26" stroke="#D9B26F" stroke-width="1.5"/>
 <path d="M50 26l12 26 28 3-21 19 6 28-25-15-25 15 6-28-21-19 28-3z" fill="#F2C86B" stroke="#E2505C" stroke-width="2.5" stroke-linejoin="round"/>
 <circle cx="50" cy="70" r="11" fill="#FFF6D8" opacity=".9"/><path d="M38 102l-4 50M50 104v58M62 102l4 50" stroke="#E2505C" stroke-width="2.5" stroke-linecap="round"/></svg></div>
<div class="floaters" id="floaters">
 {''.join(f'<span class="fl fl{i+1}"><span class="fls">{art.rogue_svg(r)}</span></span>' for i, r in enumerate(art.ROGUES[:4]))}
</div>
</div>"""


def _poster(r: dict, i: int) -> str:
    return (f'<article class="poster" style="--r:{[-3, 2, -1.5, 3, -2.5, 1.5][i % 6]}deg" data-k="{r["key"]}">'
            f'<i class="peg"></i><div class="ph">Wanted</div><div class="pic">{art.rogue_svg(r)}</div>'
            f'<h4>{r["name"]}</h4><p class="for">For: {r["wanted"]}</p><p class="spot">Spot it: {r["tell"]}</p>'
            f'<p class="caught" data-k="{r["key"]}">Caught by SafeLink: <b>…</b></p></article>')


POSTERS = "".join(_poster(r, i) for i, r in enumerate(art.ROGUES))

# ---------------------------------------------------------------- styles

CSS = r"""
/* ===== festive theme (B4) ===== */
:root{--bg:#0F3D2E;--bg2:#0B2E23;--panel:#134434;--line:rgba(255,244,224,.10);--line2:rgba(255,244,224,.2);
--ink:#FFF4E0;--mute:#DCD0B6;--dim:#AFA58D;--gold:#D9B26F;--gold2:#F0D9A8;--berry:#C8323F;
--scam:#EF5A5E;--sus:#EDAB45;--ok:#62D096;--unk:#BDB4A0}
html{background:var(--bg2)}
body{overflow-x:hidden;background:radial-gradient(900px 520px at 78% 160px,rgba(217,178,111,.16),transparent 70%),radial-gradient(900px 600px at 0 0,rgba(200,50,63,.14),transparent 70%),linear-gradient(var(--bg) 0,var(--bg) 820px,var(--bg2) 1600px)}
body:before{opacity:.02}
a{color:var(--gold2)}
:focus-visible{outline:3px solid var(--gold2);outline-offset:3px;border-radius:6px}
nav{background:linear-gradient(rgba(15,61,46,.92) 60%,transparent)}
.navlinks a.cta{background:var(--gold);color:#13281F}
.calmbtn{background:transparent;border:1px solid var(--line2);color:var(--mute);border-radius:999px;padding:6px 12px;font:inherit;font-size:.84rem;cursor:pointer;white-space:nowrap}
.calmbtn:hover{color:var(--ink);border-color:var(--gold)}
.eyebrow{color:var(--gold)}
em{color:var(--gold2)}
/* scene */
.wrap{position:relative}
.scene{position:absolute;left:50%;top:-80px;width:100vw;height:940px;transform:translateX(-50%);pointer-events:none;overflow:hidden;z-index:0}
.scene svg.plx{position:absolute;inset:0;width:100%;height:100%;will-change:transform}
.plx-far{transform:translate3d(calc(var(--px,0)*-8px),calc(var(--py,0)*40px),0)}
.plx-mid{transform:translate3d(calc(var(--px,0)*-18px),calc(var(--py,0)*80px),0)}
.plx-near{transform:translate3d(calc(var(--px,0)*-30px),calc(var(--py,0)*130px),0)}
.scene .lights{position:absolute;left:0;top:0;width:100%;height:90px}
.bulb ellipse{filter:drop-shadow(0 0 6px var(--c))}
.bulb{animation:twinkle 2.6s ease-in-out infinite}.b1{animation-delay:.5s}.b2{animation-delay:1.1s}.b3{animation-delay:1.7s}.b4{animation-delay:2.2s}
@keyframes twinkle{50%{opacity:.45}}
.tw{animation:twinkle 3.2s ease-in-out infinite}.tw1{animation-delay:1s}.tw2{animation-delay:2s}
.lantern{position:absolute;top:64px;width:64px;transform-origin:50% 0;animation:sway 5s ease-in-out infinite}
.lantern svg{display:block;width:100%;filter:drop-shadow(0 0 14px rgba(242,200,107,.45))}
.lantern.l1{left:4%}.lantern.l2{right:5%;top:76px;width:54px;animation-delay:-2s}
@keyframes sway{0%,100%{transform:rotate(-5deg)}50%{transform:rotate(5deg)}}
.floaters .fl{position:absolute;width:74px;animation:drift 18s ease-in-out infinite;opacity:.9}
.floaters .fls{display:block;transition:transform .7s cubic-bezier(.2,.8,.2,1),opacity .5s}
.floaters .fl1{left:3%;top:420px}.floaters .fl2{left:44%;top:120px;width:60px;animation-delay:-5s}
.floaters .fl3{right:3%;top:440px;width:66px;animation-delay:-9s}.floaters .fl4{left:52%;top:640px;width:58px;animation-delay:-13s}
@keyframes drift{0%,100%{transform:translate(0,0) rotate(-4deg)}33%{transform:translate(18px,-14px) rotate(4deg)}66%{transform:translate(-12px,10px) rotate(-2deg)}}
.floaters.scatter .fl1 .fls{transform:translate(-40vw,-10vh) rotate(-40deg);opacity:0}
.floaters.scatter .fl2 .fls{transform:translate(20vw,-30vh) rotate(35deg);opacity:0}
.floaters.scatter .fl3 .fls{transform:translate(40vw,10vh) rotate(30deg);opacity:0}
.floaters.scatter .fl4 .fls{transform:translate(-20vw,30vh) rotate(-30deg);opacity:0}
#snowfall{position:fixed;inset:0;pointer-events:none;z-index:1}
.wrap>*:not(.scene):not(.tscene):not(nav){position:relative;z-index:2}
nav{z-index:20!important}
/* hero */
.hero{grid-template-columns:1.05fr .95fr;gap:40px;padding:56px 0 30px}
.today{color:var(--gold);font-weight:600;font-size:.95rem;margin:0}
.hero h1{font-size:clamp(3.2rem,7.4vw,5.6rem);line-height:.98;letter-spacing:-.02em;margin:.2em 0 .25em}
.hero h1 em{display:block;font-style:italic;color:var(--gold2)}
.hero p.lead{color:#E3D8BF;font-size:1.13rem;max-width:520px}
.box{background:#FFF4E0;border:0;box-shadow:0 0 0 3px var(--gold),0 26px 60px rgba(0,0,0,.45)}
.box textarea{color:#2B2418}.box textarea::placeholder{color:#8E7F67}
.box button{background:var(--gold);color:#13281F;font-size:1rem}
.box button:hover{background:var(--gold2)}
.box.ready{box-shadow:0 0 0 3px var(--gold2),0 0 0 9px rgba(240,217,168,.25),0 26px 60px rgba(0,0,0,.45)}
.samples{gap:10px;color:var(--mute)}
.samples button{border:2px solid rgba(217,178,111,.55);color:var(--ink);font-weight:600;padding:6px 13px;background:rgba(15,61,46,.5)}
.samples button:hover{border-color:var(--gold2);background:rgba(217,178,111,.12)}
.trust span:before{color:var(--gold)}
/* snow globe */
.gwrap{position:relative;justify-self:center;width:min(100%,430px);padding:10px 0 0}
.globe{position:relative;width:100%;transform-origin:50% 92%}
.glass{position:relative;width:86%;margin:0 auto;aspect-ratio:1;border-radius:50%;overflow:hidden;
background:radial-gradient(circle at 50% 60%,rgba(217,178,111,.16),rgba(10,40,30,.55) 72%);border:3px solid rgba(255,244,224,.4);
box-shadow:0 0 90px rgba(217,178,111,.28),inset 0 0 50px rgba(255,255,255,.07),inset 0 -30px 60px rgba(0,0,0,.25)}
.glass .ground{position:absolute;left:-5%;right:-5%;bottom:-6%;height:24%;background:#EEF4F7;border-radius:50% 50% 0 0;box-shadow:inset 0 6px 10px rgba(0,0,0,.08)}
.glass .screen{position:absolute;left:50%;top:13%;width:46%;aspect-ratio:9/16;transform:translateX(-50%);border-radius:14px;overflow:hidden;background:#0A241B;border:5px solid #1B1B22;box-shadow:0 12px 30px rgba(0,0,0,.45)}
.glass .screen img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:top;opacity:0;transition:opacity .6s}
.glass .screen img.on{opacity:1}
.glass .screen .msg{position:absolute;inset:0;display:grid;place-items:center;text-align:center;padding:12px;font-size:.78rem;font-weight:600;color:var(--gold2);background:#0A241B;z-index:1}
.glass canvas{position:absolute;inset:0;width:100%;height:100%;z-index:2;pointer-events:none}
.glass .shine{position:absolute;left:14%;top:9%;width:30%;height:18%;border-radius:50%;background:radial-gradient(ellipse,rgba(255,255,255,.5),transparent 70%);transform:rotate(-30deg);z-index:3}
.gbase{position:relative;width:70%;margin:-26px auto 0;height:78px;border-radius:14px 14px 34px 34px;background:linear-gradient(#9A2E34,#5E1A1E);
box-shadow:0 22px 40px rgba(0,0,0,.5),inset 0 3px 0 rgba(255,255,255,.12);display:grid;place-items:center;align-content:center;z-index:4}
.gbase b{font-family:var(--serif);font-weight:400;font-size:1.6rem;color:var(--gold2);line-height:1}
.gbase small{color:#E9C7A4;font-size:.72rem;font-weight:600}
.globe.shake{animation:shake .5s ease-in-out infinite}
@keyframes shake{0%,100%{transform:rotate(0)}25%{transform:rotate(-4deg) translateX(-4px)}75%{transform:rotate(4deg) translateX(4px)}}
.globe.thud{animation:thud .3s ease-out}
@keyframes thud{40%{transform:translateY(4px) scaleY(.985)}}
.owlw{position:absolute;left:-6%;bottom:-6px;width:31%;z-index:5;transform-origin:50% 100%}
.owlw .owl{display:block;width:100%;overflow:visible}
.owl .eyes-happy,.owl .brows{display:none}
.owlw.alarm .brows{display:block}.owlw.alarm .pupils{transform:scale(.62);transform-origin:center;transform-box:fill-box}
.owlw.happy .eyes-open{display:none}.owlw.happy .eyes-happy{display:block}
.owlw.look .pupils{animation:look 1.4s ease-in-out infinite}
@keyframes look{0%,100%{transform:translateX(-3px)}50%{transform:translateX(3px)}}
.owlw.look .lens{animation:bob 1.2s ease-in-out infinite;transform-origin:30px 180px}
@keyframes bob{50%{transform:rotate(-8deg) translate(4px,-4px)}}
.owlw.hop{animation:hop .5s ease-out}
@keyframes hop{30%{transform:translateY(-14px) scaleY(1.04)}60%{transform:translateY(0) scaleY(.94)}}
.tag{position:absolute;right:-2%;top:30%;z-index:6;transform-origin:20% -40px;opacity:0;pointer-events:none}
.tag:before{content:"";position:absolute;left:18%;top:-40px;width:2px;height:44px;background:var(--gold)}
.tag .tg{position:relative;display:block;background:#FFF4E0;color:var(--berry);padding:12px 20px 12px 34px;border-radius:10px 40px 40px 10px;box-shadow:0 16px 30px rgba(0,0,0,.45);min-width:170px}
.tag .tg:before{content:"";position:absolute;left:12px;top:50%;width:11px;height:11px;margin-top:-5px;border-radius:50%;background:var(--bg);box-shadow:inset 0 0 0 2px var(--gold)}
.tag b{display:block;font-family:var(--serif);font-weight:400;font-size:2.2rem;line-height:1}
.tag small{display:block;font-weight:700;font-size:.8rem;color:#5E1A1E}
.tag.sus .tg{color:#A86412}.tag.ok .tg{color:#1E7A4B}.tag.unk .tg{color:#6B6455}
.tag.on{opacity:1;animation:tagdrop 1.4s cubic-bezier(.2,.9,.2,1)}
@keyframes tagdrop{0%{transform:translateY(-70px) rotate(0);opacity:0}22%{transform:translateY(0) rotate(0) scaleY(.9);opacity:1}
 34%{transform:rotate(9deg) scaleY(1.03)}52%{transform:rotate(-6deg)}70%{transform:rotate(3.5deg)}86%{transform:rotate(-1.5deg)}100%{transform:rotate(0)}}
.puff{position:absolute;width:7px;height:7px;border-radius:50%;background:#fff;opacity:0;z-index:7;pointer-events:none}
.puff.go{animation:puff .7s ease-out forwards}
@keyframes puff{0%{opacity:.95;transform:translate(0,0) scale(1)}100%{opacity:0;transform:translate(var(--dx),var(--dy)) scale(.4)}}
.gcap{display:block;text-align:center;margin:14px auto 0;font-size:.88rem;color:var(--mute);max-width:360px;min-height:2.6em}
.gcap b{color:var(--ink);word-break:break-all}.gcap a{color:inherit;text-decoration:none!important}.gcap a:hover b{color:var(--gold2)}
/* progress: baubles on a garland */
.result{background:rgba(19,68,52,.92);border-color:var(--line2);backdrop-filter:blur(4px)}
.progress .ptop b{font-family:var(--serif);font-weight:400;font-size:1.7rem}
.progress .psteps{position:relative;display:grid;grid-template-columns:repeat(5,1fr);gap:6px;margin:18px 0 6px;padding-top:6px}
.progress .psteps:before{content:"";position:absolute;left:6%;right:6%;top:4px;height:22px;border-top:2px solid rgba(127,217,168,.55);border-radius:50% 50% 0 0/100% 100% 0 0}
.progress .psteps li{position:relative;padding:54px 4px 0;text-align:center;font-size:.8rem;line-height:1.35;color:var(--dim)}
.progress .psteps li:before{content:"";position:absolute;left:50%;top:14px;width:30px;height:30px;margin-left:-15px;border-radius:50%;border:2px solid var(--line2);background:var(--bg);animation:none}
.progress .psteps li:after{content:"";position:absolute;left:50%;top:8px;width:10px;height:7px;margin-left:-5px;border-radius:2px;background:#8C7A55}
.progress .psteps li.now{color:var(--ink)}
.progress .psteps li.now:before{background:radial-gradient(circle at 35% 30%,#FFF1C9,var(--gold) 55%,#9C7A3C);border:0;box-shadow:0 0 18px rgba(240,217,168,.7);animation:swing 1s ease-in-out infinite;transform-origin:50% -6px}
.progress .psteps li.done{color:var(--mute)}
.progress .psteps li.done:before{content:"✓";top:14px;left:50%;width:30px;height:30px;margin-left:-15px;border:0;display:grid;place-items:center;color:#fff;font-weight:800;font-size:.85rem;background:radial-gradient(circle at 35% 30%,#F59AA0,var(--berry) 60%,#7E1C25)}
@keyframes swing{0%,100%{transform:rotate(-10deg)}50%{transform:rotate(10deg)}}
.pbar i{background:linear-gradient(90deg,var(--gold),var(--gold2))}
#topprog{background:#0B2E23;color:var(--ink)}#topprog i{background:linear-gradient(90deg,var(--gold),var(--gold2))}
/* result card */
.vtag{display:inline-flex;flex-direction:column;position:relative;background:#FFF4E0;color:var(--berry);padding:12px 26px 12px 40px;border-radius:12px 44px 44px 12px;margin:2px 0 8px;box-shadow:0 12px 26px rgba(0,0,0,.35);animation:tagin .6s cubic-bezier(.2,1.4,.4,1)}
.vtag:before{content:"";position:absolute;left:14px;top:50%;width:12px;height:12px;margin-top:-6px;border-radius:50%;background:var(--panel);box-shadow:inset 0 0 0 2px var(--gold)}
.vtag b{font-family:var(--serif);font-weight:400;font-size:2.6rem;line-height:1}.vtag small{font-weight:700;font-size:.85rem;color:#5E1A1E}
.vtag.sus{color:#A86412}.vtag.ok{color:#1E7A4B}.vtag.unk{color:#6B6455}
@keyframes tagin{from{transform:translateY(-24px) rotate(-6deg);opacity:0}}
.found{margin:0;text-align:center}.found img{width:180px;border-radius:16px;border:5px solid #1B1B22;box-shadow:0 0 0 3px rgba(217,178,111,.5),0 18px 36px rgba(0,0,0,.45);display:block}
.found figcaption{font-size:.8rem;color:var(--gold2);margin-top:9px}
.resgrid img{width:auto}
.pts{background:rgba(239,90,94,.16)}
.btn{background:#FFF4E0;color:#13281F!important}.btn.gold{background:var(--gold);color:#13281F!important}
.btn.copy{background:transparent;color:var(--ink)!important;border:1px solid var(--line2)}
.rblock{border-color:rgba(239,90,94,.4);background:rgba(239,90,94,.07)}.rblock a{color:var(--gold2)}
#out{scroll-margin-top:84px}
/* pinned verdict */
#pin{position:fixed;left:0;right:0;top:0;z-index:998;display:flex;align-items:center;gap:10px;padding:10px 14px;font-weight:700;font-size:.92rem;color:#fff;
background:#6B6455;box-shadow:0 10px 30px rgba(0,0,0,.45);transform:translateY(-110%);transition:transform .25s}
#pin.on{transform:none}#pin.scam{background:#A82A33}#pin.sus{background:#A86412}#pin.ok{background:#1E7A4B}
#pin span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#pin button{flex:none;background:rgba(255,255,255,.16);color:#fff;border:1px solid rgba(255,255,255,.35);border-radius:999px;padding:6px 12px;font:inherit;font-size:.82rem;cursor:pointer}
/* most wanted */
.wanted{position:relative;padding-top:20px}
.wanted .wire2{position:absolute;left:-2%;right:-2%;top:92px;height:40px;border-top:2px solid #21543F;border-radius:50% 50% 0 0/100% 100% 0 0}
.posters{display:grid;grid-template-columns:repeat(6,1fr);gap:16px;padding-top:24px}
.poster{position:relative;background:#F3E6C8;color:#2B1B1E;border-radius:4px;padding:14px 12px 14px;text-align:center;transform:rotate(var(--r));box-shadow:0 14px 30px rgba(0,0,0,.4);
background-image:radial-gradient(circle at 20% 10%,rgba(255,255,255,.5),transparent 40%),linear-gradient(transparent 92%,rgba(122,90,46,.12));transition:transform .2s}
.poster:hover{transform:rotate(0) translateY(-4px)}
.poster .peg{position:absolute;left:50%;top:-14px;width:12px;height:26px;margin-left:-6px;border-radius:3px;background:#B98A4A;box-shadow:inset -3px 0 0 rgba(0,0,0,.15)}
.poster .ph{font-family:var(--serif);font-size:1.9rem;line-height:1;color:#7A1F27;letter-spacing:.04em}
.poster .pic{width:92%;margin:6px auto 4px;background:#FFF8E8;border:2px solid #CDB68A;border-radius:6px}
.poster .pic svg{display:block;width:100%}
.poster h4{font-family:var(--serif);font-weight:400;font-size:1.45rem;margin:4px 0 2px;line-height:1.05}
.poster p{margin:4px 0;font-size:.76rem;line-height:1.35;color:#4A3A2A}.poster .for{font-weight:700}
.poster .caught{margin-top:8px;padding-top:7px;border-top:1px dashed #B89B66;font-size:.74rem;color:#7A1F27}
.poster .caught b{font-size:1rem}
/* gifts (power-ups) */
.pu article{background:var(--panel);overflow:visible;margin-top:18px}
.pu article:before{content:"";position:absolute;left:50%;top:0;bottom:0;width:14px;margin-left:-7px;background:rgba(200,50,63,.32);pointer-events:none}
.pu article:after{content:"";position:absolute;left:50%;top:-22px;width:64px;height:30px;margin-left:-32px;opacity:1;
background:radial-gradient(ellipse 15px 11px at 14px 15px,var(--berry) 96%,transparent),radial-gradient(ellipse 15px 11px at 50px 15px,var(--berry) 96%,transparent),radial-gradient(circle 7px at 32px 17px,#E25560 96%,transparent)}
.pu article>*{position:relative}
.pu .num{color:var(--gold)}
.flow div{background:var(--panel)}
.flow i{color:var(--gold);display:inline-grid;place-items:center;width:44px;height:44px;border-radius:8px;border:2px dashed rgba(217,178,111,.5);font-size:1.3rem;font-style:normal}
.counters{background:rgba(11,46,35,.6)}
.counters .c-ok b{color:var(--gold2)}
.mini{border-radius:6px 16px 16px 6px}
.hills{position:relative;height:120px;margin-top:40px;pointer-events:none}
.hills svg{position:absolute;left:50%;bottom:-70px;width:100vw;height:160px;transform:translateX(-50%)}
body.calm .scene .floaters,body.calm #snowfall,body.calm .glass canvas{display:none}
body.calm *,body.calm *:before,body.calm *:after{animation:none!important;transition:none!important}
@media (prefers-reduced-motion:reduce){#snowfall,.floaters{display:none}*,*:before,*:after{animation:none!important;transition:none!important}}
@media (max-width:1000px){.posters{grid-template-columns:repeat(3,1fr)}}
@media (max-width:860px){.hero{grid-template-columns:1fr;gap:34px;padding-top:30px}.gwrap{width:min(100%,360px)}.floaters .fl2,.floaters .fl4{display:none}.lantern{display:none}}
@media (max-width:560px){.posters{grid-template-columns:repeat(2,1fr);gap:14px}.navlinks{gap:8px}.calmbtn{padding:6px 9px;font-size:.76rem}.navlinks a.cta{padding:7px 10px;font-size:.8rem}
 .progress .psteps{grid-template-columns:1fr;gap:4px}.progress .psteps:before{display:none}.progress .psteps li{text-align:left;padding:8px 0 8px 44px}
 .progress .psteps li:before,.progress .psteps li.done:before{left:4px;top:4px;margin-left:0}.progress .psteps li:after{left:14px;top:-2px;margin-left:0}
 .tag{right:-4%}.tag b{font-size:1.7rem}.tag .tg{min-width:140px}.found img{width:100%;max-width:240px;margin:0 auto}#pin .why{display:none}.floaters .fl{width:52px}}
"""

CSS += r"""
/* fixes after preview round 1 */
nav{background:transparent;transition:background .25s,box-shadow .25s}
nav.stuck{background:rgba(11,46,35,.94);box-shadow:0 10px 30px rgba(0,0,0,.25)}
.hero h1{font-size:clamp(3rem,6.4vw,5rem)}
.floaters .fl2{left:46%;top:250px}
.floaters .fl4{left:auto;right:30%;top:230px}
.owlw{bottom:66px;left:-8%;width:30%}
.gcap{padding:0 6%}
.resgrid .found img{width:190px;max-width:100%}
.pu article:before{top:0;bottom:auto;height:36px;border-radius:0 0 4px 4px;background:var(--berry);opacity:.85}
@media (max-width:860px){.br.dk,br.dk{display:none}.floaters{display:none}.owlw{bottom:70px;left:-6%}}
"""

HILLS = ('<div class="hills" aria-hidden="true"><svg viewBox="0 0 1440 160" preserveAspectRatio="none">'
         '<path d="M0 90 Q 260 30 560 80 T 1100 60 T 1440 70 V160 H0z" fill="#E7EFF3" opacity=".9"/>'
         '<path d="M0 120 Q 360 70 760 110 T 1440 100 V160 H0z" fill="#F7FAFB"/></svg></div>')

# ---------------------------------------------------------------- markup

HERO = """<section class="hero">
  <div>
    <!--NEWPILL-->
    <p class="today">✨ <span id="today">–</span> here today</p>
    <h1>Don't open<br class="dk"> that link.<em>We'll unwrap it<br class="dk"> for you.</em></h1>
    <p class="lead">SafeLink opens it inside a sealed cloud computer, far from your phone, and tells you in seconds
    if it's after your OTP, card, UPI PIN or Aadhaar.</p>
    <form class="box" id="f"><textarea id="u" placeholder="Paste the link or the whole SMS…" autocomplete="off" aria-label="Suspicious link or SMS"></textarea><button>Unwrap safely</button></form>
    <div class="samples">Try one:
      <button type="button" data-u="Your Aramex parcel is on hold. Confirm address: https://aramex.track-qp.com">📦 Parcel fee</button>
      <button type="button" data-u="Dear customer your SBI account will be blocked today. Update KYC now at https://sbi-kyc-update.top/login and enter OTP">🏦 Fake SBI KYC</button>
      <button type="button" data-u="Dear consumer your electricity power will be disconnected tonight at 9.30pm because your previous month bill was not update. Please immediately contact our electricity officer 9876543210">💡 Power cut</button>
      <button type="button" data-u="https://www.flipkart.com">🛒 flipkart.com</button>
    </div>
    <div class="trust"><span>No app, no login</span><span>Opened in an isolated Luxor VM</span><span>Also on ASI:One</span></div>
  </div>
  <div class="gwrap" id="gwrap">
    <div class="globe" id="globe">
      <div class="glass"><div class="ground"></div><div class="screen" id="showcase"><div class="msg">Loading real catches…</div></div><canvas id="gsnow"></canvas><i class="shine"></i></div>
      <div class="gbase"><b>SafeLink</b><small>a sealed Luxor VM inside</small></div>
    </div>
    <div class="owlw" id="owl">{OWL}</div>
    <div class="tag" id="tag" aria-live="polite"><span class="tg"><b></b><small></small></span></div>
    <span class="gcap" id="gcap"></span>
  </div>
</section>
"""

WANTED = """<section class="block wanted" id="wanted">
  <div class="sechead"><div><div class="eyebrow">India's most wanted this Christmas</div><h2>The scammers SafeLink <em>catches</em></h2></div>
  <p>Six tricks that land in Indian phones every day. The count on each poster is live: real links people checked here.</p></div>
  <div class="wire2"></div>
  <div class="posters">{POSTERS}</div>
</section>
"""

SCRIPT = r"""<canvas id="snowfall" aria-hidden="true"></canvas>
<script>
const $=s=>document.querySelector(s),out=$('#out');
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const rel=u=>String(u||'').replace(/^https?:\/\/[^/]+/,'');
const calm=()=>document.body.classList.contains('calm')||matchMedia('(prefers-reduced-motion: reduce)').matches;
const SENDER_TIP="Check who sent it: real banks and couriers text from short sender IDs (like AX-SBIINB), not a personal mobile number.";
const CLS={SCAM:'scam',SUSPICIOUS:'sus','NO RED FLAGS':'ok'},ICON={SCAM:'🚨',SUSPICIOUS:'⚠️','NO RED FLAGS':'✅'};
const TAG={SCAM:['Scam!',"Don't open it"],SUSPICIOUS:['Careful!',"Don't type anything into it"],'NO RED FLAGS':['Looks fine','No red flags found'],"COULDN'T OPEN":["Couldn't open",'Treat it as unsafe']};
const tagOf=v=>TAG[v]||TAG["COULDN'T OPEN"];
function countUp(el,to){const from=+el.dataset.v||0;if(from===to){el.textContent=to.toLocaleString('en-IN');return}
  const t0=performance.now(),d=1100;el.dataset.v=to;
  (function f(t){const p=Math.min(1,(t-t0)/d),e=1-Math.pow(1-p,3);el.textContent=Math.round(from+(to-from)*e).toLocaleString('en-IN');if(p<1)requestAnimationFrame(f)})(t0)}
function loadCounters(){fetch('/api/counters').then(r=>r.json()).then(c=>{
  document.querySelectorAll('.num[data-k]').forEach(el=>countUp(el,c[el.dataset.k]||0));const n=c.visitors_today||1;$('#today').textContent=n.toLocaleString('en-IN')+(n===1?' person':' people')})}
function loadPowerups(){fetch('/api/powerups').then(r=>r.json()).then(p=>{
  const a=p.fetch.address||'';$('#f-addr').textContent=a?a.slice(0,12)+'…'+a.slice(-6):'@safelink';$('#f-n').textContent=p.fetch.checks;
  $('#f-asi').href=p.fetch.asi_url;$('#f-av').href=p.fetch.agentverse_url||'https://agentverse.ai';
  const s=p.luxor.selftest||{},t=s.timings||{},lc=p.luxor.last_check;
  $('#l-sess').textContent=s.session_id?s.session_id.slice(0,8)+'…'+s.session_id.slice(-4):'–';
  $('#l-tim').textContent=t.create_s!=null?`${t.create_s}s · ${t.exec_s}s · ${t.read_s}s`:'–';$('#l-n').textContent=p.luxor.checks;
  $('#s-commit').href=p.shelled.commit_url;
  if(lc){$('#l-thumb').innerHTML=`<img src="${esc(rel(lc.screenshot_url))}" alt=""><div class="small"><span class="mini ${CLS[lc.verdict]||'unk'}">${esc(lc.verdict)}</span><br><b>${esc(lc.domain)}</b><br><span class="muted">opened in a Luxor VM in ${esc(lc.seconds)} s</span><br><a href="/c/${lc.id}">See report →</a></div>`;
}})}
function loadRogues(){fetch('/api/rogues').then(r=>r.json()).then(d=>{document.querySelectorAll('.caught[data-k]').forEach(p=>{const n=(d.counts||{})[p.dataset.k]||0;
  p.innerHTML=n?`Caught by SafeLink: <b>${n.toLocaleString('en-IN')}</b>`:'Not caught here yet. Seen one? <b>Paste it</b>'})}).catch(()=>{})}

(function(){const n=document.querySelector('nav');const f=()=>n&&n.classList.toggle('stuck',scrollY>30);addEventListener('scroll',f,{passive:true});f()})();
/* ---------- snow inside the globe ---------- */
const gc=$('#gsnow'),gx=gc.getContext('2d');let flakes=[],storm=0,gw=0,gh=0;
function sizeG(){const r=gc.getBoundingClientRect(),d=Math.min(2,devicePixelRatio||1);gw=r.width;gh=r.height;gc.width=gw*d;gc.height=gh*d;gx.setTransform(d,0,0,d,0,0)}
function seedG(){flakes=Array.from({length:70},()=>({x:Math.random()*gw,y:Math.random()*gh,r:1+Math.random()*2.4,vx:0,vy:.2+Math.random()*.4}))}
function stepG(){gx.clearRect(0,0,gw,gh);const cx=gw/2,cy=gh/2;
  for(const f of flakes){if(storm>0){const a=Math.atan2(f.y-cy,f.x-cx)+1.6;f.vx+=Math.cos(a)*.35*storm+(Math.random()-.5)*.6*storm;f.vy+=Math.sin(a)*.35*storm-.1*storm}
    f.vx*=.95;f.vy=f.vy*.95+.02;f.x+=f.vx;f.y+=f.vy;
    if(f.y>gh*.86){f.y=gh*.86;f.vy=0;f.vx*=.5;if(storm>0)f.vy=-2-Math.random()*3*storm}
    if(f.x<0)f.x+=gw;if(f.x>gw)f.x-=gw;if(f.y<0)f.y=0;
    gx.beginPath();gx.arc(f.x,f.y,f.r,0,7);gx.fillStyle='rgba(255,255,255,.9)';gx.fill()}
  if(storm>0&&!busy)storm=Math.max(0,storm-.01);if(!calm())requestAnimationFrame(stepG)}
sizeG();seedG();stepG();addEventListener('resize',()=>{sizeG();seedG()});

/* ---------- snowfall over the page ---------- */
(function(){const c=$('#snowfall'),x=c.getContext('2d');let W,H,F;
  function size(){W=c.width=innerWidth;H=c.height=innerHeight;F=Array.from({length:Math.round(W/22)},()=>({x:Math.random()*W,y:Math.random()*H,r:.8+Math.random()*2,s:.3+Math.random()*.7,w:Math.random()*6}))}
  size();addEventListener('resize',size);
  (function t(){x.clearRect(0,0,W,H);if(!calm()){for(const f of F){f.y+=f.s;f.w+=.01;f.x+=Math.sin(f.w)*.3;if(f.y>H){f.y=-4;f.x=Math.random()*W}
    x.beginPath();x.arc(f.x,f.y,f.r,0,7);x.fillStyle='rgba(255,255,255,.75)';x.fill()}}requestAnimationFrame(t)})()})();

/* ---------- parallax (scroll + mouse), eased ---------- */
(function(){const sc=document.querySelector('.scene');if(!sc)return;let px=0,py=0,wx=0,wy=0,raf=0;
  function tick(){px+=(wx-px)*.08;py+=(wy-py)*.08;sc.style.setProperty('--px',px.toFixed(3));sc.style.setProperty('--py',py.toFixed(3));
    raf=(Math.abs(wx-px)+Math.abs(wy-py)>.001)?requestAnimationFrame(tick):0}
  const kick=()=>{if(!raf&&!calm())raf=requestAnimationFrame(tick)};
  addEventListener('scroll',()=>{wy=Math.min(scrollY/innerHeight,1.5);kick()},{passive:true});
  addEventListener('pointermove',e=>{if(e.pointerType!=='mouse')return;wx=e.clientX/innerWidth*2-1;kick()},{passive:true})})();

/* ---------- the scene reacting to a check ---------- */
let busy=false,slides=[],si=0,st=null;
function owl(mood){const o=$('#owl');o.classList.remove('alarm','happy','look');if(mood)o.classList.add(mood)}
function tag(v){const t=$('#tag');t.className='tag';if(!v)return;const [a,b]=tagOf(v);t.querySelector('b').textContent=a;t.querySelector('small').textContent=b;
  void t.offsetWidth;t.className='tag on '+(CLS[v]||'unk');
  setTimeout(()=>{const g=$('#globe');g.classList.remove('thud');void g.offsetWidth;g.classList.add('thud');puff()},300)}
function puff(){if(calm())return;const w=$('#gwrap'),t=$('#tag').getBoundingClientRect(),b=w.getBoundingClientRect();
  for(let i=0;i<8;i++){const p=document.createElement('i');p.className='puff';p.style.left=(t.left-b.left+30+Math.random()*90)+'px';p.style.top=(t.bottom-b.top-6)+'px';
    p.style.setProperty('--dx',(Math.random()*80-40)+'px');p.style.setProperty('--dy',(-10-Math.random()*26)+'px');w.appendChild(p);requestAnimationFrame(()=>p.classList.add('go'));setTimeout(()=>p.remove(),800)}}
function scatter(){const f=$('#floaters');if(!f)return;f.classList.add('scatter');setTimeout(()=>f.classList.remove('scatter'),1700)}
function screenMsg(t){const s=$('#showcase');s.querySelectorAll('img').forEach(i=>i.classList.remove('on'));let m=s.querySelector('.msg');if(!m){m=document.createElement('div');m.className='msg';s.appendChild(m)}m.style.display='';m.textContent=t}
function screenImg(src,alt){const s=$('#showcase');const m=s.querySelector('.msg');if(m)m.style.display='none';s.querySelectorAll('img').forEach(i=>i.classList.remove('on'));
  let im=s.querySelector('img.mine');if(!im){im=document.createElement('img');im.className='mine';s.appendChild(im)}im.alt=alt;im.src=src;im.classList.add('on')}

/* ---------- warning text, copy, pinned verdict ---------- */
function warnText(r){const d=r.domain?String(r.domain).split('/')[0]:'this message',url=r.id?location.origin+'/c/'+r.id:location.origin;
  if(r.verdict==='SCAM')return '⚠️ Scam alert: don\'t open '+d+'. '+(r.summary||'')+' Checked by SafeLink: '+url;
  if(r.verdict==='SUSPICIOUS')return '⚠️ Careful with '+d+'. '+(r.summary||'')+' Checked by SafeLink: '+url;
  if(r.verdict==='NO RED FLAGS')return '✅ SafeLink found no red flags on '+d+'. Still, never share an OTP or PIN. Report: '+url;
  return 'SafeLink couldn\'t open '+d+'. Treat it as unsafe until you know who sent it. '+url}
async function copyWarn(r,btn){const t=warnText(r);try{await navigator.clipboard.writeText(t)}catch(e){const a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();try{document.execCommand('copy')}catch(_){}a.remove()}
  if(btn){const o=btn.dataset.o||btn.textContent;btn.dataset.o=o;btn.textContent='Warning copied';setTimeout(()=>btn.textContent=o,2200)}}
function pin(r){let b=$('#pin');if(!b){b=document.createElement('div');b.id='pin';b.setAttribute('role','status');document.body.appendChild(b)}
  if(!r){b.classList.remove('on');return}
  const v=r.verdict,d=r.domain?String(r.domain).split('/')[0]:'this message',[a,s]=tagOf(v);
  b.className=CLS[v]||'unk';b.innerHTML='<span>'+(ICON[v]||'❔')+' '+esc(a)+' '+esc(d)+'. '+esc(s)+'</span><button type="button" class="why">See why</button><button type="button" class="cp">Copy warning</button><button type="button" class="x" aria-label="Close">×</button>';
  b.querySelector('.why').onclick=()=>out.scrollIntoView({behavior:'smooth',block:'start'});b.querySelector('.cp').onclick=e=>copyWarn(r,e.target);b.querySelector('.x').onclick=()=>b.classList.remove('on');
  void b.offsetWidth;b.classList.add('on')}

/* ---------- progress ---------- */
const STEPS=[[0,'Starting a sealed Luxor cloud browser'],[1.2,'Opening the link inside it, not on your phone'],[3,'Following every redirect and reading the page'],[5.5,'Checking phishing lists and the domain\'s age'],[7.5,'Weighing the signals']];
const REPORT_BLOCK=`<div class="rblock"><h3>Report and block it</h3><ol>
 <li><b>Block the sender</b> and delete the message. Don't reply, not even "STOP".</li>
 <li><b>Report it to the government:</b> <a href="https://sancharsaathi.gov.in/sfc/" target="_blank" rel="noopener">Sanchar Saathi → Chakshu</a> (takes 2 minutes, helps get the number cut off).</li>
 <li><b>Lost money or shared an OTP?</b> Call <a href="tel:1930">1930</a> right away, then report at <a href="https://cybercrime.gov.in" target="_blank" rel="noopener">cybercrime.gov.in</a>. The first hour matters most.</li></ol></div>`;
let ptimer=null;
function topbar(on,label,pct){let b=$('#topprog');if(!b){b=document.createElement('div');b.id='topprog';b.innerHTML='<i></i><span></span>';b.onclick=()=>out.scrollIntoView({behavior:'smooth',block:'center'});document.body.appendChild(b)}
  b.classList.toggle('on',!!on);if(label!=null)b.querySelector('span').textContent=label;if(pct!=null)b.querySelector('i').style.width=pct+'%'}
function startProgress(){const t0=performance.now();busy=true;pin(null);tag(null);owl('look');$('#globe').classList.add('shake');storm=1.6;window.G3D&&(G3D.shake(true),G3D.message('Unwrapping it inside the sealed globe…'));
  screenMsg('Unwrapping it inside the sealed globe…');$('#gcap').textContent='Step 1 of 5: '+STEPS[0][1];
  out.innerHTML=`<div class="result progress"><div class="ptop"><div class="spinner"></div><b>Unwrapping your link</b><span class="muted small" id="pel">0.0 s</span></div>
   <ol class="psteps">${STEPS.map(s=>'<li>'+s[1]+'</li>').join('')}</ol>
   <p class="muted small">Usually 6 to 12 seconds. Nothing from the page can reach your phone.</p></div>`;
  clearInterval(ptimer);ptimer=setInterval(()=>{const e=(performance.now()-t0)/1000;const el=$('#pel');if(!el){clearInterval(ptimer);return}
    el.textContent=e.toFixed(1)+' s';
    let cur=0;document.querySelectorAll('.psteps li').forEach((li,i)=>{li.className=e>=STEPS[i][0]?((i+1<STEPS.length&&e>=STEPS[i+1][0])?'done':'now'):'';if(e>=STEPS[i][0])cur=i});
    const bt=$('#f button');if(bt)bt.textContent=['Starting…','Opening…','Following…','Checking…','Deciding…'][cur];
    $('#gcap').textContent=`Step ${cur+1} of ${STEPS.length}: ${STEPS[cur][1]}`;
    topbar(1,`Step ${cur+1} of ${STEPS.length}: ${STEPS[cur][1]} (${e.toFixed(0)} s)`,Math.min(95,100*(1-Math.exp(-e/5))))},100)}
function stopScene(){$('#globe').classList.remove('shake');storm=.4;window.G3D&&G3D.shake(false)}
function show(r){
  clearInterval(ptimer);topbar(0,null,100);stopScene();const bt=$('#f button');if(bt)bt.textContent='Unwrap safely';
  const v=r.verdict,cls=CLS[v]||'unk';
  owl(v==='NO RED FLAGS'?'happy':(v==='SCAM'||v==='SUSPICIOUS')?'alarm':null);$('#owl').classList.add('hop');setTimeout(()=>$('#owl').classList.remove('hop'),600);
  tag(v);if(v==='SCAM'||v==='SUSPICIOUS')scatter();
  if(r.screenshot_url){screenImg(rel(r.screenshot_url),'What was inside: '+(r.domain||''));window.G3D&&G3D.shot(rel(r.screenshot_url))}else{const mt=r.kind==='text'?'No link in this one, so we read the words.':(r.note||'Nothing could be opened.');screenMsg(mt);window.G3D&&G3D.message(mt)}
  $('#gcap').innerHTML=r.domain?`<b>${esc(String(r.domain).split('/')[0])}</b> ${esc(r.brand?'pretends to be '+r.brand:(r.summary||''))}`:esc(r.summary||'');
  pin(r);
  const sig=r.signals||[];
  const reasons=sig.length?sig.map(x=>'<li><span class="pts">+'+x.points+'</span><span><span class="area">'+esc(x.area)+'</span>'+esc(x.reason)+'</span></li>').join('')
    :(r.reasons||[]).map(x=>'<li><span class="dot"></span>'+esc(x)+'</li>').join('');
  const tl=[...new Set(sig.map(x=>x.tip).filter(Boolean))].slice(0,3);
  if(sig.length&&!sig.some(x=>x.key==='phone'))tl.push(SENDER_TIP);
  const rb=(v==='SCAM'||v==='SUSPICIOUS')?REPORT_BLOCK:'';
  const tips=tl.length?'<div class="tips"><h3>Next time, look for</h3><ul>'+tl.map(t=>'<li>'+esc(t)+'</li>').join('')+'</ul></div>':'';
  const [ta,tb]=tagOf(v),vt=`<div class="vtag ${cls}"><b>${esc(ta)}</b><small>${esc(tb)}</small></div>`;
  const wa='https://wa.me/?text='+encodeURIComponent(warnText(r));
  const share=(v!=='SCAM'&&v!=='SUSPICIOUS')?'':`<button type="button" class="btn copy" id="cpw">Copy warning</button><a class="btn wa" href="${wa}" target="_blank" rel="noopener">Warn family on WhatsApp</a>`;
  if(r.kind==='text'){out.innerHTML=`<div class="result ${cls}">${vt}
   <ul class="reasons" style="margin-top:12px">${reasons||'<li><span class="dot ok"></span>No scam signs in the text.</li>'}</ul>${tips}${rb}
   <div class="actions">${share}</div><p class="muted small">No link found, so only the words were checked.</p></div>`}
  else{out.innerHTML=`<div class="result ${cls}"><div class="resgrid"><div>${vt}
   <p class="sumline">${esc(r.summary||'')}</p>
   <h2 class="domain" style="font-size:2rem">${esc(r.domain)}${r.final_domain&&r.final_domain!==r.domain?' <span class="muted" style="font-size:1.1rem">→ '+esc(r.final_domain)+'</span>':''}</h2>
   <ul class="reasons">${reasons||'<li><span class="dot ok"></span>No red flags found.</li>'}</ul>${tips}${rb}
   ${(r.good||[]).length?'<h3>Good signs</h3><ul class="goods">'+r.good.map(g=>'<li>'+esc(g)+'</li>').join('')+'</ul>':''}
   ${r.note?'<p class="muted small">'+esc(r.note)+'</p>':''}
   ${r.real_site?'<p class="real">✔ Real site: <b>'+esc(r.real_site)+'</b></p>':''}
   <div class="actions"><a class="btn gold" href="/c/${r.id}">Open full report</a>${share}</div>
   <p class="muted small">${esc(r.ref)}, checked in ${esc(r.seconds)} s${r.isolated_vm?', opened in a sealed Luxor VM':''}</p></div>
   ${r.screenshot_url?`<figure class="found"><img src="${esc(rel(r.screenshot_url))}" alt="Screenshot of what the link opened"><figcaption>What was inside</figcaption></figure>`:''}</div></div>`}
  const c=$('#cpw');if(c)c.onclick=e=>copyWarn(r,e.target);
  setTimeout(()=>out.scrollIntoView({behavior:'smooth',block:'start'}),1100);
  loadCounters();loadRecent();loadPowerups();loadRogues();
}
async function poll(id,t0){const r=await (await fetch('/api/checks/'+id)).json();
  if(r.status==='done')return show(r);
  if(Date.now()-t0>25000){clearInterval(ptimer);topbar(0);stopScene();owl(null);$('#f button').textContent='Unwrap safely';out.innerHTML='<div class="result">Taking too long. Treat the link as unsafe and try again.</div>';return}
  setTimeout(()=>poll(id,t0),1200)}
async function go(u){
  startProgress();
  const res=await fetch('/api/check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:u})});
  const r=await res.json();
  if(!res.ok){clearInterval(ptimer);topbar(0);stopScene();owl(null);$('#f button').textContent='Unwrap safely';out.innerHTML='<div class="result">'+esc(r.error||'Something went wrong')+'</div>';return}
  if(r.status==='checking')return poll(r.id,Date.now());show(r)}
$('#f').onsubmit=e=>{e.preventDefault();const u=$('#u').value.trim();if(u)go(u)};
$('#u').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();$('#f').requestSubmit()}};
document.querySelectorAll('.samples button').forEach(b=>b.onclick=()=>{const u=$('#u');u.value=b.dataset.u;u.focus();u.setSelectionRange(u.value.length,u.value.length);$('#f').classList.add('ready');setTimeout(()=>$('#f').classList.remove('ready'),1200)});
function ago(t){if(!t)return'';const d=Math.max(0,Date.now()/1000-t);return d<60?'just now':d<3600?Math.floor(d/60)+' min ago':d<86400?Math.floor(d/3600)+' h ago':Math.floor(d/86400)+' d ago'}
function loadRecent(){fetch('/api/checks?limit=6&verdict=SCAM,SUSPICIOUS').then(r=>r.json()).then(d=>{
  $('#recent').innerHTML=d.checks.length?d.checks.map(c=>`<div class="row"><span class="mini ${CLS[c.verdict]||'unk'}">${esc(c.verdict)}</span>
   <span>${esc(c.domain)}${c.brand?' <span class="muted">· pretends to be '+esc(c.brand)+'</span>':''}</span><span class="muted small">${esc(ago(c.last_checked_at))}${c.isolated_vm?' · Luxor VM':''}</span><a href="/c/${c.id}">report →</a></div>`).join(''):'None yet.'})}
/* globe slideshow of real catches when idle */
function loadShowcase(){fetch('/api/showcase').then(r=>r.json()).then(d=>{slides=d.checks||[];if(busy)return;if(!slides.length){screenMsg('Paste a link to see what\'s inside.');return}
  $('#showcase').innerHTML='<div class="msg" style="display:none"></div>'+slides.map((c,i)=>`<img src="${esc(rel(c.screenshot_url))}" alt="Real screenshot from a Luxor VM: ${esc(c.domain)}" class="${i?'':'on'}">`).join('');
  si=0;paint();clearInterval(st);st=setInterval(()=>{if(busy)return;si=(si+1)%slides.length;paint()},4600)})}
function paint(){if(busy)return;const c=slides[si];document.querySelectorAll('#showcase img').forEach((im,i)=>im.classList.toggle('on',i===si));storm=Math.max(storm,.5);window.G3D&&(G3D.shot(rel(c.screenshot_url)),G3D.storm(.6));
  tag(c.verdict);
  $('#gcap').innerHTML=`<a href="/c/${c.id}"><b>${esc(c.domain.split('/')[0])}</b> ${esc(c.verdict==='NO RED FLAGS'?'no red flags found':(c.brand?'pretends to be '+c.brand:(c.reasons||[])[0]||'caught as a scam'))}<br><span>Really opened in a Luxor VM, ${esc(ago(c.last_checked_at||c.checked_at))}</span></a>`}
loadCounters();loadRecent();loadPowerups();loadShowcase();loadRogues();setInterval(()=>{loadCounters();loadRecent()},15000);
</script>"""

# ---------------------------------------------------------------- 3D snow globe (three.js, loaded lazily)

THREE_URL = "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.min.js"

GLOBE3D = r"""<script type="module">
/* A real 3D diorama inside the snow globe: snowy ground, pines, a gift and a phone whose screen shows the real
   Luxor screenshot, with 3D snow. It turns toward your mouse, storms while a link is being checked, and falls back
   to the drawn 2D globe on reduced motion, Calm view, no WebGL, or any error. */
const glass=document.querySelector('.glass');
const quiet=()=>document.body.classList.contains('calm')||matchMedia('(prefers-reduced-motion: reduce)').matches;
function webgl(){try{const c=document.createElement('canvas');return !!(c.getContext('webgl2')||c.getContext('webgl'))}catch(e){return false}}
async function boot(){
 if(!glass||quiet()||!webgl())return;
 const THREE=await import('__THREE__');
 const cv=document.createElement('canvas');cv.className='g3d';cv.setAttribute('aria-hidden','true');glass.appendChild(cv);
 const R=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true,powerPreference:'low-power'});
 R.setPixelRatio(Math.min(2,devicePixelRatio||1));R.outputColorSpace=THREE.SRGBColorSpace;
 const S=new THREE.Scene(),C=new THREE.PerspectiveCamera(34,1,.1,50);C.position.set(0,.55,6.4);C.lookAt(0,.05,0);
 S.add(new THREE.HemisphereLight(0xfff1d6,0x0f3d2e,1.25));
 const key=new THREE.DirectionalLight(0xffe2a8,1.6);key.position.set(3,4,4);S.add(key);
 const glow=new THREE.PointLight(0xf0d9a8,6,7,1.6);glow.position.set(0,.4,1.6);S.add(glow);
 const W=new THREE.Group();S.add(W);
 const mat=(c,r=.8,m=0)=>new THREE.MeshStandardMaterial({color:c,roughness:r,metalness:m});
 // ground with soft snow mounds
 const ground=new THREE.Mesh(new THREE.CylinderGeometry(2.25,2.25,.5,64),mat(0xf2f7f9,.95));ground.position.y=-1.62;W.add(ground);
 [[-1.1,-1.36,.6,.55],[1.2,-1.4,.2,.5],[.2,-1.4,1.3,.42],[-.4,-1.42,-1.1,.5]].forEach(([x,y,z,s])=>{const m=new THREE.Mesh(new THREE.SphereGeometry(s,24,16),mat(0xffffff,.95));m.scale.y=.35;m.position.set(x,y,z);W.add(m)});
 // pines
 function pine(x,z,s){const g=new THREE.Group();
  const trunk=new THREE.Mesh(new THREE.CylinderGeometry(.07,.09,.3,10),mat(0x5a3a1e));trunk.position.y=.15;g.add(trunk);
  [[.55,.62,.45],[.44,.52,.8],[.32,.42,1.12]].forEach(([r,h,y],i)=>{const c=new THREE.Mesh(new THREE.ConeGeometry(r,h,18),mat(i%2?0x1f5a41:0x1a4c37,.85));c.position.y=y;g.add(c);
   const sn=new THREE.Mesh(new THREE.ConeGeometry(r*.55,h*.42,18),mat(0xffffff,.9));sn.position.y=y+h*.29;g.add(sn)});
  const star=new THREE.Mesh(new THREE.OctahedronGeometry(.09),new THREE.MeshStandardMaterial({color:0xd9b26f,emissive:0x7a5a20,metalness:.6,roughness:.3}));star.position.y=1.42;g.add(star);
  const bulbs=[0xffe08a,0xff8a80,0x9be7c4];for(let i=0;i<9;i++){const a=i*2.1,y=.55+i*.08,r=.5-i*.045;
   const b=new THREE.Mesh(new THREE.SphereGeometry(.035,8,8),new THREE.MeshStandardMaterial({color:bulbs[i%3],emissive:bulbs[i%3],emissiveIntensity:1.2}));b.position.set(Math.cos(a)*r,y,Math.sin(a)*r);g.add(b)}
  g.position.set(x,-1.42,z);g.scale.setScalar(s);W.add(g);return g}
 pine(-1.35,-.1,.95);pine(1.4,-.35,.8);pine(-.9,-.95,.6);
 // gift
 const gift=new THREE.Group();const box=new THREE.Mesh(new THREE.BoxGeometry(.42,.34,.42),mat(0xc8323f,.6));gift.add(box);
 [[.44,.36,.08],[.08,.36,.44]].forEach(([a,b,c])=>gift.add(new THREE.Mesh(new THREE.BoxGeometry(a,b,c),mat(0xd9b26f,.35,.5))));
 gift.position.set(.95,-1.2,.95);gift.rotation.y=.5;W.add(gift);
 // the phone with the real screenshot
 const phone=new THREE.Group();
 const body=new THREE.Mesh(new THREE.BoxGeometry(1.22,2.18,.13),mat(0x1b1b22,.4,.3));phone.add(body);
 const screenMat=new THREE.MeshBasicMaterial({color:0xffffff});const scr=new THREE.Mesh(new THREE.PlaneGeometry(1.1,2.04),screenMat);scr.position.z=.067;phone.add(scr);
 phone.position.set(0,-.05,.25);phone.rotation.x=-.05;W.add(phone);
 const loader=new THREE.TextureLoader();let curTex=null;
 function setTex(t){t.colorSpace=THREE.SRGBColorSpace;const im=t.image;if(im&&im.width){const want=1.1/2.04,have=im.width/im.height;
   t.wrapS=t.wrapT=THREE.ClampToEdgeWrapping;if(have>want){t.repeat.set(want/have,1);t.offset.set((1-want/have)/2,0)}else{t.repeat.set(1,have/want);t.offset.set(0,1-have/want)}}
  if(curTex&&curTex!==t)curTex.dispose();curTex=t;screenMat.map=t;screenMat.needsUpdate=true}
 function msgTex(text){const c=document.createElement('canvas');c.width=330;c.height=612;const x=c.getContext('2d');x.fillStyle='#0A241B';x.fillRect(0,0,330,612);
  x.fillStyle='#F0D9A8';x.font='600 26px Inter,system-ui,sans-serif';x.textAlign='center';const words=String(text).split(' ');let line='',y=280,lines=[];
  for(const w of words){const t=line?line+' '+w:w;if(x.measureText(t).width>270){lines.push(line);line=w}else line=t}lines.push(line);
  y=306-lines.length*18;for(const l of lines){x.fillText(l,165,y);y+=38}const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t}
 // 3D snow
 const N=420,pos=new Float32Array(N*3),vel=new Float32Array(N*3);
 for(let i=0;i<N;i++){const r=2.1*Math.cbrt(Math.random()),th=Math.random()*6.283,ph=Math.acos(2*Math.random()-1);
  pos[i*3]=r*Math.sin(ph)*Math.cos(th);pos[i*3+1]=r*Math.cos(ph);pos[i*3+2]=r*Math.sin(ph)*Math.sin(th);vel[i*3+1]=-(.15+Math.random()*.25)}
 const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(pos,3));
 const dot=document.createElement('canvas');dot.width=dot.height=32;const dx=dot.getContext('2d');const gr=dx.createRadialGradient(16,16,0,16,16,16);gr.addColorStop(0,'rgba(255,255,255,1)');gr.addColorStop(.6,'rgba(255,255,255,.8)');gr.addColorStop(1,'rgba(255,255,255,0)');dx.fillStyle=gr;dx.fillRect(0,0,32,32);
 const snow=new THREE.Points(geo,new THREE.PointsMaterial({size:.075,map:new THREE.CanvasTexture(dot),transparent:true,depthWrite:false}));S.add(snow);
 let storm=0,shake=false,px=0,py=0,tx=0,ty=0,last=performance.now(),t0=last,dirty=true;
 function size(){const s=glass.clientWidth;R.setSize(s,s,false);cv.style.width=cv.style.height=s+'px'}
 size();addEventListener('resize',size);
 addEventListener('pointermove',e=>{const b=glass.getBoundingClientRect();tx=Math.max(-1,Math.min(1,(e.clientX-(b.left+b.width/2))/(innerWidth/2)));ty=Math.max(-1,Math.min(1,(e.clientY-(b.top+b.height/2))/(innerHeight/2)))},{passive:true});
 let visible=true;new IntersectionObserver(es=>{visible=es[0].isIntersecting}).observe(glass);
 function frame(now){const dt=Math.min(.05,(now-last)/1000);last=now;const t=(now-t0)/1000;
  if(visible&&!quiet()){px+=(tx-px)*.06;py+=(ty-py)*.06;
   W.rotation.y=Math.sin(t*.35)*.22+px*.45;W.rotation.x=py*.12;
   if(shake){W.position.x=Math.sin(t*38)*.06;W.rotation.z=Math.sin(t*31)*.05}else{W.position.x*=.85;W.rotation.z*=.85}
   phone.position.y=-.05+Math.sin(t*1.3)*.04;
   const p=geo.attributes.position.array;
   for(let i=0;i<N;i++){const k=i*3;let x=p[k],y=p[k+1],z=p[k+2];
    if(storm>0){const a=Math.atan2(z,x)+1.5;vel[k]+=Math.cos(a)*1.6*storm*dt;vel[k+2]+=Math.sin(a)*1.6*storm*dt;vel[k+1]+=(1.2*storm-.4)*dt*(Math.random()*2)}
    vel[k]*=.97;vel[k+2]*=.97;vel[k+1]=vel[k+1]*.97-.012;
    x+=vel[k]*dt*2;y+=vel[k+1]*dt*2;z+=vel[k+2]*dt*2;
    if(y<-1.35){y=2.05;x=(Math.random()-.5)*2.6;z=(Math.random()-.5)*2.6;vel[k+1]=-(.15+Math.random()*.25)}
    const d=Math.hypot(x,y,z);if(d>2.2){x*=2.18/d;y*=2.18/d;z*=2.18/d;vel[k]*=-.3;vel[k+2]*=-.3}
    p[k]=x;p[k+1]=y;p[k+2]=z}
   geo.attributes.position.needsUpdate=true;if(storm>0&&!shake)storm=Math.max(0,storm-dt*.5);
   R.render(S,C)}
  requestAnimationFrame(frame)}
 window.G3D={shot(url){if(!url)return;loader.load(url,setTex)},message(t){setTex(msgTex(t))},storm(l){storm=Math.max(storm,l)},shake(on){shake=on;if(on)storm=Math.max(storm,1.6)}};
 const cur=document.querySelector('#showcase img.on');if(cur)G3D.shot(cur.getAttribute('src'));else G3D.message('Paste a link to see what\'s inside');
 glass.classList.add('g3d-on');requestAnimationFrame(frame);
}
(window.requestIdleCallback||setTimeout)(()=>boot().catch(e=>{console.warn('3D globe off:',e);document.querySelector('.glass .g3d')?.remove();glass&&glass.classList.remove('g3d-on')}),{timeout:1500});
</script>""".replace("__THREE__", THREE_URL)

CSS += r"""
/* ===== 3D round ===== */
.glass .g3d{position:absolute;inset:0;width:100%;height:100%;z-index:2;display:block}
.glass.g3d-on .screen,.glass.g3d-on #gsnow,.glass.g3d-on .ground{display:none}
.glass .shine{z-index:4}
/* tilt toward the pointer */
.gwrap{perspective:1000px}
.globe{transform:rotateX(var(--tx,0deg)) rotateY(var(--ty,0deg));transform-style:preserve-3d;transition:transform .25s ease-out}
.globe.shake{animation:shake3 .5s ease-in-out infinite}
@keyframes shake3{0%,100%{rotate:0deg;translate:0}25%{rotate:-4deg;translate:-4px 0}75%{rotate:4deg;translate:4px 0}}
.globe.thud{animation:thud3 .3s ease-out}@keyframes thud3{40%{translate:0 4px;scale:1 .985}}
.posters,.pu{perspective:900px}
.poster,.pu article{transform:rotate(var(--r,0deg)) rotateX(var(--tx,0deg)) rotateY(var(--ty,0deg));transform-style:preserve-3d;transition:transform .2s ease-out,box-shadow .2s}
.poster:hover{transform:rotate(0deg) rotateX(var(--tx,0deg)) rotateY(var(--ty,0deg)) translateY(-6px);box-shadow:0 24px 40px rgba(0,0,0,.5)}
.pu article:hover{box-shadow:0 26px 50px rgba(0,0,0,.45)}
/* polished gold button with a light sweep */
.box button{position:relative;isolation:isolate;overflow:hidden;border:2px solid #8A6A2E;color:#2B1A00;text-shadow:0 1px 0 rgba(255,246,200,.7);
background:linear-gradient(180deg,#FFF3CC 0%,#F0D9A8 18%,#D9B26F 46%,#B98E45 58%,#D6AE66 80%,#F3DDAE 100%);
box-shadow:inset 0 2px 1px rgba(255,255,255,.85),inset 0 -3px 4px rgba(110,72,20,.45),0 4px 0 #7A5A26,0 8px 18px rgba(217,178,111,.35);transition:transform .12s,box-shadow .12s}
.box button:after{content:"";position:absolute;z-index:-1;top:-20%;bottom:-20%;left:0;width:34%;background:linear-gradient(105deg,transparent,rgba(255,255,255,.8) 50%,transparent);transform:translateX(-130%) skewX(-18deg);animation:sweep 4.5s ease-in-out infinite;pointer-events:none}
@keyframes sweep{0%,45%{transform:translateX(-130%) skewX(-18deg)}85%,100%{transform:translateX(420%) skewX(-18deg)}}
.box button:hover{background:linear-gradient(180deg,#FFF6D8 0%,#F4DFB3 18%,#E0BC7C 46%,#C39A52 58%,#DDB672 80%,#F6E3BA 100%)}
.box button:active{transform:translateY(3px);box-shadow:inset 0 2px 1px rgba(255,255,255,.85),inset 0 -3px 4px rgba(110,72,20,.45),0 1px 0 #7A5A26}
/* glossy bubble sample chips */
.samples button{position:relative;overflow:hidden;color:#fff;font-weight:700;border:2px solid #7A1F27;background:#C8323F;
box-shadow:inset 0 -4px 0 rgba(0,0,0,.18),0 3px 0 #7A1F27;text-shadow:0 1px 0 rgba(0,0,0,.25);transition:transform .18s cubic-bezier(.34,1.56,.64,1)}
.samples button:nth-of-type(2){background:#1F7A43;border-color:#0F4424;box-shadow:inset 0 -4px 0 rgba(0,0,0,.18),0 3px 0 #0F4424}
.samples button:nth-of-type(3){background:#D9A441;border-color:#7A5A16;box-shadow:inset 0 -4px 0 rgba(0,0,0,.14),0 3px 0 #7A5A16;color:#2B1A00;text-shadow:0 1px 0 rgba(255,246,200,.6)}
.samples button:nth-of-type(4){background:#2F6FA8;border-color:#173C5E;box-shadow:inset 0 -4px 0 rgba(0,0,0,.18),0 3px 0 #173C5E}
.samples button:before{content:"";position:absolute;left:10%;right:10%;top:3px;height:36%;border-radius:999px;background:linear-gradient(rgba(255,255,255,.5),rgba(255,255,255,.05));pointer-events:none}
.samples button:hover{transform:translateY(-2px) rotate(-2deg);border-color:inherit;background-color:inherit}
.samples button:nth-of-type(even):hover{transform:translateY(-2px) rotate(2deg)}
.samples button:active{transform:translateY(2px) scale(.96)}
.navlinks a.cta{background:linear-gradient(180deg,#FFF3CC,#D9B26F 55%,#C79E58);box-shadow:inset 0 1px 0 rgba(255,255,255,.8),0 3px 0 #7A5A26;color:#2B1A00}
/* Pip blinks and follows the pointer */
.owlw .pupils{translate:var(--ex,0px) var(--ey,0px);transition:translate .15s ease-out}
.owlw.blink .eyes-open{transform:scaleY(.08);transform-origin:center;transform-box:fill-box}
.owlw .eyes-open{transition:transform .06s}
body.calm .globe,body.calm .poster,body.calm .pu article{transform:rotate(var(--r,0deg))!important}
@media (prefers-reduced-motion:reduce){.globe,.poster,.pu article{transform:rotate(var(--r,0deg))!important}}
@media (hover:none){.globe,.poster,.pu article{--tx:0deg;--ty:0deg}}
"""

TILT_JS = r"""<script>
/* 3D tilt toward the pointer for the globe, posters and gift cards; Pip's eyes follow and he blinks. */
(function(){if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
 const calm=()=>document.body.classList.contains('calm');
 function tilt(el,max){el.addEventListener('pointermove',e=>{if(calm()||e.pointerType!=='mouse')return;const b=el.getBoundingClientRect();
   el.style.setProperty('--ty',(((e.clientX-b.left)/b.width-.5)*max).toFixed(1)+'deg');el.style.setProperty('--tx',((.5-(e.clientY-b.top)/b.height)*max).toFixed(1)+'deg')});
  el.addEventListener('pointerleave',()=>{el.style.setProperty('--tx','0deg');el.style.setProperty('--ty','0deg')})}
 document.querySelectorAll('.poster').forEach(p=>tilt(p,16));document.querySelectorAll('.pu article').forEach(p=>tilt(p,8));
 const g=document.getElementById('globe'),gw=document.getElementById('gwrap'),owl=document.getElementById('owl');
 addEventListener('pointermove',e=>{if(calm()||e.pointerType!=='mouse')return;
  if(g&&gw){const b=gw.getBoundingClientRect(),cx=b.left+b.width/2,cy=b.top+b.height/2;
   g.style.setProperty('--ty',Math.max(-1,Math.min(1,(e.clientX-cx)/innerWidth*2))*9+'deg');g.style.setProperty('--tx',Math.max(-1,Math.min(1,(cy-e.clientY)/innerHeight*2))*6+'deg')}
  if(owl){const b=owl.getBoundingClientRect(),ox=b.left+b.width/2,oy=b.top+b.height*.4,dx=e.clientX-ox,dy=e.clientY-oy,d=Math.hypot(dx,dy)||1;
   owl.style.setProperty('--ex',(dx/d*3.2).toFixed(2)+'px');owl.style.setProperty('--ey',(dy/d*2.6).toFixed(2)+'px')}},{passive:true});
 (function blink(){setTimeout(()=>{if(owl&&!calm()){owl.classList.add('blink');setTimeout(()=>{owl.classList.remove('blink');if(Math.random()<.3){setTimeout(()=>{owl.classList.add('blink');setTimeout(()=>owl.classList.remove('blink'),120)},180)}},120)}blink()},2200+Math.random()*3200)})();
})();
</script>"""
