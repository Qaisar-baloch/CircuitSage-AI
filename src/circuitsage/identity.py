import streamlit as st


def identity(status, title, subtitle):
    # Draw an original isometric microcontroller with copper tracks.
    pins = ''.join(f'<path d="M{x} 27v-14 M{x} 113v14 M27 {x}h-14 M113 {x}h14"/>' for x in range(35,110,10))
    tracks = ''.join(f'<path d="M{20+i*13} 150v-{20+i*4}l-24 -24h-60"/>' for i in range(6))
    art=f"""<svg viewBox="0 0 310 180" xmlns="http://www.w3.org/2000/svg"><defs><pattern id="grid" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#709baa"/></pattern></defs><rect width="310" height="180" fill="url(#grid)" opacity=".55"/><g transform="translate(107 1) rotate(30 70 70) skewX(-12)" stroke="#84eac7" fill="none" stroke-width="1.5">{tracks}<g transform="rotate(180 70 70)">{tracks}</g><rect x="27" y="34" width="86" height="86" rx="9" fill="#052135"/><g stroke="#ffc275" stroke-width="4">{pins}</g><rect x="27" y="27" width="86" height="86" rx="9" fill="#174358"/><rect x="36" y="36" width="68" height="68" rx="5" fill="#092333"/><path d="M42 70H56L64 49L76 90L83 70H98" stroke="#92ffbb" stroke-width="4"/><circle cx="44" cy="44" r="2" fill="#ffc275"/></g></svg>"""
    st.markdown("""<style>
    .block-container{max-width:1120px;padding-top:4.4rem;padding-bottom:4rem}
    [data-testid=stDecoration],[data-testid=stToolbar]{display:none}
    [data-testid=stCaptionContainer] p,small{color:#4b6570!important}
    [data-testid=stSidebar] [data-testid=stVerticalBlock]{gap:.75rem}
    [data-testid=stSidebar] [role=radiogroup]{gap:3px}
    [data-testid=stSidebar] [role=radiogroup] label{padding:9px 14px;border-radius:10px;width:100%;margin:0}
    [data-testid=stSidebar] [role=radiogroup] label:hover{background:#d7e8e2}
    [data-testid=stSidebar] [role=radiogroup] label:has(input:checked){background:#103748;color:white}
    [data-testid=stSidebar] [role=radiogroup] label>div:first-child{position:absolute;opacity:0}
    [data-testid=stSidebar] [role=radiogroup] label:focus-within{outline:2px solid #08745d}
    [data-testid=stSidebar] [role=radiogroup] label p{font-weight:600;letter-spacing:.1px}
    [data-testid=stHorizontalBlock] [data-testid=stButton] button{border:1px solid #d5e0dc;border-left:4px solid #199575;background:white;color:#123445;min-height:60px;box-shadow:0 3px 6px #14352908}
    [data-testid=stHorizontalBlock] [data-testid=stButton] button:hover{border-color:#10816e;background:#e1f7ee}
    [data-testid=stAppViewContainer]{background:#f5f7f6;color:#102f3c}
    [data-testid=stSidebar]{background:#e6eeeb}
    .brand{font-size:23px;font-weight:800;letter-spacing:-1px;color:#0d3841;margin-bottom:12px}
    .brand span{color:#08745d}
    .mast{background:linear-gradient(112deg,#0b2233,#103945 78%,#125457);color:white;position:relative;overflow:hidden;padding:28px 32px;border-radius:20px;margin:0 0 16px}
    .mast svg{position:absolute;width:32%;height:100%;right:0;top:0}
    .mast b{font-size:11px;letter-spacing:2px;color:#a6f6c6}.mast h1{font-size:clamp(25px,3vw,40px);max-width:70%;color:white;letter-spacing:-1.6px;line-height:1.13;padding:13px 0}
    .mast p{width:68%;font-size:15px;color:#dae7ec;margin:0}
    .reply{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.65}
    [data-testid=stChatMessage],[data-testid=stMetric]{background:white;padding:16px;border:1px solid #d5e5e0;border-radius:16px}
    [data-testid=stChatInput]{border:2px solid #118069;border-radius:18px}
    [data-testid=stButton] button{border-radius:13px;min-height:44px}
    button[kind=primary]{background:#096951;border-color:#096951}
    .step{color:#08735b;font-weight:700;letter-spacing:1.4px;font-size:11px;margin:4px 0 12px}
    @media(max-width:600px){.mast{padding:21px}.mast svg{opacity:.22}.mast h1,.mast p{width:100%;max-width:100%;position:relative}}
    </style>""",unsafe_allow_html=True)
    st.markdown(f'<div class="mast">{art}<b>CIRCUITSAGE &nbsp; / &nbsp; {status}</b><h1 dir="auto">{title}</h1><p dir="auto">{subtitle}</p></div>',unsafe_allow_html=True)
