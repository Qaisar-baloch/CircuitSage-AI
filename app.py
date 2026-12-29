"""RepoPilot AI · Streamlit entry point."""
import hashlib
import threading
import os
import time
import re
from html import escape

import streamlit as st

from agent import AIError, SUMMARY, analyze, validate_key
from github_client import GitHubError, GitHubLimit, parse_repo
from memory_store import STYLES, MemoryErrorSafe, load_profile, profile_id, save_profile
from tools import RepositoryTools

st.set_page_config(page_title="RepoPilot AI", page_icon=":material/hub:", layout="wide")
s = st.session_state


def setting(name):
    if os.getenv(name):
        return os.environ[name]
    try:
        return st.secrets.get(name, "")
    except FileNotFoundError:
        return ""


def reset():
    s.update(pending=None, source=None, messages=[], summary="", events=[], problem="")


def invalidate():
    s.models = []
    s.key_error = ""


def use_recent(repo):
    s.url = "https://github.com/" + repo


def persist():
    if s.identity:
        try:
            save_profile(uri, s.identity, s.style, s.recent)
        except MemoryErrorSafe as exc:
            s.identity = None
            st.warning(str(exc))


def answer(question):
    context = ([{"role": "assistant", "content": s.summary}] if s.summary else []) + s.messages
    try:
        stage = st.empty()
        stage.info("Preparing the README brief…" if question == SUMMARY else "Reviewing your question…")
        source = s.source
        events = s.events
        ui_thread = threading.current_thread()

        def report(event):
            events.append(event)
            if threading.current_thread() is ui_thread:
                stage.info(event)

        source.report = report
        try:
            result = analyze(key, s.models, source, context, s.style, question)
        finally:
            source.report = events.append
            stage.empty()
        if question == SUMMARY and not s.summary:
            s.summary = result
        else:
            s.messages.extend([{"role": "user", "content": question},
                               {"role": "assistant", "content": result}])
        s.problem = ""
    except AIError as exc:
        s.problem = str(exc)
    except Exception:
        s.problem = "Could not complete the analysis. Retry or validate the Gemini key again."


def show_text(value):
    # Disable remote Markdown images in generated content.
    st.markdown(value.replace("![", r"\!["))


def chart(rows):
    if not rows:
        st.caption("GitHub reported no language data.")
        return
    colors = ["#2fbf91", "#539bf5", "#b083ef", "#eda55b", "#ea789a", "#8191a6"]
    bars = "".join(
        f'<div style="background:{colors[min(i,5)]};width:{row["percent"]}%"></div>'
        for i, row in enumerate(rows)
    )
    st.html(f'<div style="display:flex;border-radius:8px;overflow:hidden;height:12px">{bars}</div>')
    for i, row in enumerate(rows[:5]):
        st.html(f'<div style="float:right;font-variant-numeric:tabular-nums">{row["percent"]:.2f}%</div>'
                f'<span style="color:{colors[i]}">●</span> {escape(row["language"])}')
    with st.expander("Usage by language"):
        for row in rows:
            st.progress(min(row["percent"] / 100, 1.0),
                        text=f"{row['language']} · {row['bytes']:,} bytes · {row['percent']:.2f}%")


if "source" not in s:
    reset()
    invalidate()
    s.update(recent=[], identity=None, style=STYLES[0], url="")

st.html("""<style>
.block-container{max-width:1220px;padding-top:3rem}
[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums;font-weight:600}
[data-testid="stForm"]{border:1px solid #8191a650;border-radius:14px}
[data-testid="stBaseButton-primary"],button[kind="primary"]{background:#21834a;color:white;border:1px solid #31965b}
.brand{font:600 12px monospace;letter-spacing:1.6px;color:#27ae80}
</style>""")
uri = setting("MONGODB_URI")
with st.sidebar:
    st.markdown("### :material/hub: RepoPilot AI")
    if st.button("New Chat", use_container_width=True):
        s.messages = []
        s.problem = ""
    if st.button("Clear Analysis", use_container_width=True):
        reset()
        s.url = ""
    st.divider()
    st.markdown("**Gemini connection**")
    configured = (setting("GEMINI_API_KEY") or setting("GOOGLE_API_KEY") or "").strip()
    if configured:
        key = configured
        st.caption("Managed by the app owner · shared quota")
    else:
        key = st.text_input("Gemini API key", type="password", key="api_input",
                            on_change=invalidate, placeholder="Paste your key").strip()
        st.link_button("Get a Gemini key ↗", "https://aistudio.google.com/apikey")

    # Only a fingerprint is retained for validation of an owner-managed key.
    fingerprint = hashlib.sha256(key.encode()).hexdigest() if key else ""
    changed = fingerprint != s.get("validated_for")
    if changed:
        invalidate()
        s.validated_for = fingerprint
    retry = st.button("Reconnect" if configured else "Validate key",
                      disabled=not key, use_container_width=True)
    connected_now = False
    if key and (changed or retry):
        invalidate()
        try:
            with st.spinner("Checking available Gemini models…"):
                s.models = validate_key(key, s.events.append)
                connected_now = True
        except AIError as exc:
            s.key_error = str(exc)
        except Exception:
            s.key_error = "Could not connect to Gemini. Check the key and retry."
    if s.models:
        st.success(f"Gemini connected · {s.models[0]}")
    elif s.key_error:
        st.error(s.key_error)
    else:
        st.caption("GitHub is available. Add a Gemini key to enable chat and analysis.")
    st.divider()
    st.markdown("**Memory**")
    if uri:
        if s.identity:
            st.caption("Atlas connected · preferences and recent repositories")
            if st.button("Disconnect profile"):
                s.identity, s.recent, s.style = None, [], STYLES[0]
                reset()
                st.rerun()
        else:
            with st.form("profile", clear_on_submit=True):
                password = st.text_input("Private profile password", type="password",
                                         help="Use a random 24+ character password. Reuse it to restore your profile.")
                if st.form_submit_button("Open or create profile"):
                    try:
                        identity = profile_id(password)
                        style, recent = load_profile(uri, identity)
                        s.identity, s.style, s.recent = identity, style, recent
                        reset()
                        st.rerun()
                    except MemoryErrorSafe as exc:
                        st.warning(str(exc))
    else:
        st.caption("Session only · Atlas is optional")
    st.selectbox("Answer style", STYLES, key="style", on_change=persist)
    if s.recent:
        st.markdown("**Recent repositories**")
        for item in s.recent:
            st.button(item, key="recent_" + item, on_click=use_recent, args=(item,),
                      use_container_width=True)

st.html('<div class="brand">◈ &nbsp; GITHUB &nbsp; / &nbsp; PUBLIC REPOSITORIES</div>')
st.title("RepoPilot AI")
st.caption("Explore a repository, understand its documentation and ask technical questions.")
with st.form("repository"):
    entry, action = st.columns([3, 1], vertical_alignment="bottom")
    entry.text_input("GitHub repository URL", key="url", placeholder="https://github.com/pallets/flask")
    submitted = action.form_submit_button("Analyze Repository", type="primary", use_container_width=True)

def browser_fetch(repo):
    """Public GETs from the visitor's browser, without cookies or API keys."""
    component = st.components.v2.component(
        "repopilot_public_fetch",
        html='<button type="button">Load through my browser</button><div role="status"></div>',
        css="button{font:inherit;background:#21834a;color:white;border:0;border-radius:8px;padding:10px 16px;cursor:pointer}div{margin-top:6px}",
        js="""
        export default function({parentElement, data, setTriggerValue}) {
          const btn = parentElement.querySelector("button");
          const status = parentElement.querySelector("div[role=status]");
          btn.onclick = async () => {
            btn.disabled = true;
            const get = async (path, label) => {
              status.textContent = "Reading " + label + "…";
              const r = await fetch("https://api.github.com/repos/" + data.repo + path,
                {credentials:"omit", redirect:"error", referrerPolicy:"no-referrer",
                 signal: AbortSignal.timeout(20000)});
              if (r.status === 404 && path === "/readme") return null;
              if (!r.ok) {
                const reset = Number(r.headers.get("x-ratelimit-reset"));
                let msg = "GitHub returned " + r.status + " for " + label + ".";
                if (r.headers.get("x-ratelimit-remaining") === "0" && reset)
                  msg += " Retry after " + new Date(reset*1000).toLocaleString();
                if (r.status === 404) msg += " Check the public repository URL.";
                throw new Error(msg);
              }
              return await r.json();
            };
            try {
              const info = await get("", "repository details");
              if (info.private || info.visibility !== "public") throw new Error("Public repositories only.");
              const languages = await get("/languages", "languages");
              const readme = await get("/readme", "README");
              status.textContent = "Preparing dashboard…";
              setTriggerValue("snapshot", {info, languages, readme});
            } catch (e) {
              status.textContent = e.message + " Check the URL and connection or try again later.";
              btn.disabled = false;
            }
          };
        }
        """,
    )
    return component(key="public_" + repo, data={"repo": repo},
                     on_snapshot_change=lambda: None).snapshot


def load_repository(repo, payload=None):
    source = RepositoryTools(repo, s.events.append)
    if payload is not None:
        source.client.use_browser(payload)
        s.events.append("Browser · received public GitHub responses")
    progress = st.empty()
    def report(event):
        s.events.append(event)
        progress.caption(event)
    source.report = report
    try:
        source.collect()
    finally:
        source.report = s.events.append
        progress.empty()
    s.source = source
    s.loaded_at = time.monotonic()
    s.pending = None
    s.problem = ""
    s.recent = [repo] + [r for r in s.recent if r.lower() != repo.lower()][:9]
    persist()
    if s.models:
        answer(SUMMARY)


if submitted:
    previous = s.source
    reset()
    try:
        repo = parse_repo(s.url)
        if (previous and previous.client.repo.lower() == repo.lower()
                and time.monotonic() - s.get("loaded_at", 0) < 600):
            s.source = RepositoryTools(repo, s.events.append)
            s.source.results = previous.results
            s.events.append("Session cache · reused repository data under 10 minutes old")
            if s.models:
                answer(SUMMARY)
        else:
            load_repository(repo)
    except GitHubLimit as exc:
        s.pending = repo
        s.problem = str(exc)
    except GitHubError as exc:
        s.problem = str(exc)
    except Exception:
        s.problem = "Unable to load repository data. Check your connection and retry."
    st.rerun()

if connected_now and s.source and not s.summary and not submitted:
    answer(SUMMARY)

if s.get("pending"):
    st.warning(s.problem or "The server has reached GitHub's anonymous limit.")
    st.caption(f"Fetch {s.pending} directly from GitHub using your browser's anonymous quota. "
               "The public results return to this app for analysis. No GitHub key is used.")
    if hasattr(st.components, "v2"):
        payload = browser_fetch(s.pending)
        if payload:
            try:
                load_repository(s.pending, payload)
                st.rerun()
            except GitHubError as exc:
                st.error(str(exc))
    else:
        st.info("Update Streamlit to 1.53 or later to enable browser loading.")
elif s.problem:
    st.error(s.problem)

if s.source:
    data = s.source.results
    info = data["Repository Info"]
    doc = data["README Reader"]
    url = "https://github.com/" + s.source.client.repo
    title, link = st.columns([4, 1])
    title.subheader(f"{info['owner']} / {info['name']}")
    link.link_button("View on GitHub ↗", url)
    if info["description"]:
        st.text(info["description"])
    for col, label, value in zip(st.columns(3), ["Stars", "Forks", "Open issues + PRs"],
                                [info["stars"], info["forks"], info["open_issues_and_prs"]]):
        col.container(border=True).metric(label, f"{value:,}")

main, side = st.columns([1.85, 1])
with side:
    if s.source:
        with st.container(border=True):
            st.subheader("Languages")
            st.caption("Share of bytes measured by GitHub")
            chart(data["Language Analyzer"])
    with st.container(border=True):
        st.subheader("Agent Activity")
        if not s.events:
            st.caption("Tool executions will appear here.")
        for event in reversed(s.events[-14:]):
            st.caption(event)
    if s.source:
        with st.expander("README source"):
            st.caption(doc["status"])
            st.code(doc["text"], language=None)
            st.link_button("Open README ↗", url + "#readme")

with main:
    if not s.source:
        with st.container(border=True):
            st.subheader("Start with a public repository")
            st.write("Paste a GitHub URL above or choose an example, then select **Analyze Repository**.")
            for col, repo in zip(st.columns(2), ["pallets/flask", "fastapi/fastapi"]):
                col.button(repo, on_click=use_recent, args=(repo,), use_container_width=True)
            st.divider()
            st.markdown("**What can I ask?**")
            st.caption("How do I run the project locally?  ·  Which components does the README describe?")
    else:
        with st.container(border=True):
            st.subheader("Repository brief")
            if doc["status"] != "Complete":
                st.warning(doc["status"])
            if s.summary:
                show_text(s.summary)
            elif s.models:
                if st.button("Generate README summary and technical explanation"):
                    answer(SUMMARY)
                    st.rerun()
            else:
                st.info("GitHub data loaded. " + ("Check the Gemini connection in the sidebar." if key else "Enter a Gemini key in the sidebar to enable AI analysis and chat."))
            st.caption("Evidence includes metadata, languages and up to 32,000 README characters. Source files are excluded.")
        st.subheader("Ask RepoPilot")
        for message in s.messages:
            with st.chat_message(message["role"]):
                if message["role"] == "user":
                    st.text(message["content"])
                else:
                    show_text(message["content"])

hint = "Analyze a public repository first"
if s.source:
    hint = "Ask about setup, architecture or usage…" if s.models else "Connect Gemini in the sidebar to enable chat"
question = st.chat_input(hint, max_chars=2000, disabled=not (s.source and s.models))
if question and question.strip() and s.source and s.models:
    with main:
        with st.chat_message("user"):
            st.text(question)
        with st.chat_message("assistant"):
            answer(question.strip())
    st.rerun()
