"""Run on the Windows host with Playwright, Chrome and the existing Linux worker container."""
import json
from pathlib import Path
from secrets import token_urlsafe
from subprocess import PIPE,Popen
import sys
from threading import Thread

from playwright.sync_api import sync_playwright,expect
from scripts.dashboard_loopback import relay

SHOTS=Path("reports/screenshots")
CHECKS=Path("reports/browser_checks.json")
LIVE=Path("reports/browser_live.json")
live="--live" in sys.argv
recovery="--recovery" in sys.argv
assert not (live and recovery)
if live and LIVE.exists():
    raise RuntimeError("Preserve the existing live checkpoint.")
SHOTS.mkdir(exist_ok=True)
checks={"provider":"fixtures","viewports":[],"console_errors":[],"http_errors":[],"failures":[]}
args=dict(operator=token_urlsafe(),reviewer=token_urlsafe(),live=live)


def record(page):
    # Collect categories and status only. Never log request contents, headers or response text.
    page.on("pageerror",lambda e:checks["console_errors"].append("script error"))
    page.on("console",lambda m:checks["console_errors"].append(
        "http" if "Failed to load resource" in m.text else "other") if m.type=="error" else None)
    page.on("response",lambda r:checks["http_errors"].append(r.status) if r.status>=400 else None)
    page.on("requestfailed",lambda r:checks["failures"].append(r.failure.split()[0]))


def button(page,name):
    return page.get_by_role("button",name=name,exact=True)


def nav(page,name):
    if page.viewport_size["width"]<=900:
        button(page,"Toggle navigation").click()
    page.locator("#sidebar").get_by_role("button",name=name,exact=True).click()


def shot(page,name):
    assert not page.locator("#credential").input_value()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),"horizontal overflow: "+name
    page.evaluate("document.fonts.ready")
    page.screenshot(path=SHOTS/(name+".png"),animations="disabled",full_page=True)


def sign(page,role):
    page.locator("#credential").fill(args[role])
    page.locator("#connect-btn").click()
    expect(page.locator("#workspace")).to_be_visible(timeout=25000)
    expect(page.locator(".role")).to_contain_text(role.capitalize())


def stream(page):
    nav(page,"AI assistant")
    page.locator(".composer textarea").fill("What is the IT shift handover code?")
    button(page,"Send").click()
    expect(page.locator(".assistant .citation").first).to_be_visible(timeout=60000)
    expect(page.locator(".stream-status")).to_have_text("complete")
    citation=page.locator(".assistant .citation").first.inner_text()
    assert "it-handover-guide.txt" in citation
    saved=page.locator(".restore input").input_value()
    assert saved
    if live:
        LIVE.write_text(json.dumps(dict(citation=citation,usage=page.locator(".usage").inner_text(),
                                        status="complete"),indent=2)+"\n")
    shot(page,"assistant-live" if live else "assistant")
    button(page,"New conversation").click()
    page.locator(".restore input").fill(saved)
    button(page,"Restore").click()
    expect(page.locator(".stream-status")).to_have_text("Restored")
    expect(page.locator(".assistant .citation").first).to_have_text(citation)


def no_storage(page):
    assert page.evaluate("""async()=> !localStorage.length && !sessionStorage.length &&
        !document.cookie && !(await indexedDB.databases()).length""")
    assert all(args[role] not in page.url and args[role] not in page.content()
               for role in ("operator","reviewer"))


def walk(browser,url):
    ctx=browser.new_context(viewport=dict(width=1440,height=960))
    page=ctx.new_page()
    page.set_default_timeout(12000)
    record(page)
    page.goto(url)
    expect(page.locator('#connect-btn .icon')).to_be_visible()
    if live:
        sign(page,"operator")
        stream(page)
        no_storage(page)
        return
    if recovery:
        sign(page,"operator")
        button(page,"Toggle navigation").click()
        expect(page.locator("#workspace")).to_have_class("compact")
        button(page,"Toggle navigation").click()
        nav(page,"AI assistant")
        message=page.locator(".composer textarea")
        message.fill("What is the lunar allowance for staff?")
        button(page,"Send").click()
        expect(page.locator(".assistant .message-text")).to_have_text(
            "I don't have information on that",timeout=45000)
        button(page,"New conversation").click()
        message.fill("What is the IT shift handover code?")
        button(page,"Send").click()
        expect(page.locator(".restore input")).not_to_have_value("")
        button(page,"Stop").click()
        expect(page.locator(".stream-status")).to_have_text("Interrupted")
        button(page,"Retry question").click()
        expect(message).to_have_value("What is the IT shift handover code?")
        page.reload()
        expect(page.locator("#credential")).to_be_empty()
        no_storage(page)
        checks.update(exact_fallback=True,stop=True,manual_retry=True,reauthentication=True)
        return
    shot(page,"connect")
    checks["stream_checks"]=page.evaluate(r"""async()=>{
      const {readEvents}=await import('/static/js/api.js');
      const frame=(i,event,data)=>'id: '+i+'\r\nevent: '+event+'\r\ndata: '+data+'\r\n\r\n';
      const meta=frame(1,'meta','{}');
      const source=meta+': heartbeat\r\n\r\n'+frame(2,'delta','{"text":"réunion 🗂"}')+
        frame(3,'usage','{}')+frame(4,'done','{}');
      const read=async(s,split=false)=>{
        const out=[];
        const bytes=new TextEncoder().encode(s);
        await readEvents(new ReadableStream({start(c){
          if(split)for(const b of bytes)c.enqueue(Uint8Array.of(b));else c.enqueue(bytes);
          c.close();
        }}),(e,d)=>out.push(d.text||e));
        return out;
      };
      const output=await read(source,true);
      if(output.join('|')!=='meta|réunion 🗂|usage|done'||(await read(source)).join('|')!==output.join('|'))throw Error('split');
      let failures=0;
      for(const s of [meta,meta+frame(2,'done','bad'),meta+frame(1,'done','{}'),meta+frame(2,'error','{}')]){
        try{await read(s);}catch{failures++;}
      }
      return {split:true,batched:true,rejected:failures};
    }""")
    assert checks["stream_checks"]["rejected"]==4
    page.locator("#credential").fill(token_urlsafe())
    page.locator("#connect-btn").click()
    expect(page.locator("#login-error")).to_contain_text("Invalid")
    sign(page,"operator")
    expect(page.locator(".chart img")).to_have_count(5)
    page.wait_for_function("[...document.querySelectorAll('.chart img')].every(i=>i.complete&&i.naturalWidth>0)")
    checks["metrics"]=page.locator(".metric strong").all_inner_texts()
    checks["charts"]=page.locator(".chart img").count()
    for w,h in [(1440,960),(1280,860),(768,1024),(390,844)]:
        page.set_viewport_size(dict(width=w,height=h))
        page.wait_for_timeout(200)
        shot(page,"overview-"+str(w))
        checks["viewports"].append(w)
    nav(page,"Customer intelligence")
    button(page,"Use telco:demo").click()
    button(page,"Predict churn").click()
    expect(page.locator(".score")).to_have_text("28.33%")
    shot(page,"customer-mobile")
    print("Dashboard and churn passed",flush=True)
    page.set_viewport_size(dict(width=1440,height=960))
    for tab,action,expected in [("Revenue prediction","Predict revenue","458.71"),("Segmentation","Find segment","Cluster 1")]:
        page.get_by_role("tab",name=tab).click()
        button(page,"Use retail:12347").click()
        button(page,action).click()
        expect(page.locator(".tab-pane.active .score")).to_contain_text(expected)
    shot(page,"customer")
    nav(page,"Overview")
    button(page,"Expand Monthly gross sales").click()
    expect(page.locator("dialog img")).to_be_visible()
    button(page,"Actual size").click()
    button(page,"Fit to window").click()
    page.keyboard.press("Escape")
    page.get_by_label("Analytics source").select_option("retail")
    expect(page.locator(".chart img")).to_have_count(1)
    page.get_by_label("Analytics source").select_option("telco")
    expect(page.locator(".chart img")).to_have_count(3)
    nav(page,"Support tickets")
    button(page,"Urgent issue").click()
    button(page,"Analyze ticket").click()
    expect(page.locator("table")).to_contain_text("[REDACTED]")
    shot(page,"tickets")
    nav(page,"Document analyser")
    page.get_by_label("Input format").select_option("pdf")
    page.locator("input[type=file]").set_input_files("reports/document_samples/partial.pdf")
    for skill in ["Python","FastAPI","PostgreSQL","Docker"]:
        page.get_by_label("New skill").fill(skill)
        button(page,"Add").click()
    button(page,"Analyze document").click()
    expect(page.locator(".score")).to_have_text("75 / 100")
    shot(page,"document")
    nav(page,"Knowledge base")
    page.get_by_placeholder("Find a policy",exact=False).fill("IT-HAN-100 handover")
    button(page,"Search").click()
    expect(page.get_by_text("it-handover-guide.txt",exact=True).first).to_be_visible(timeout=45000)
    shot(page,"search")
    page.get_by_role("tab",name="Ingest document").click()
    page.locator("input[type=file]").set_input_files(dict(name="demo.txt",mimeType="text/plain",
       buffer=b"Safety example: <img src=x onerror=alert(1)> in fictional onboarding checklist."))
    page.get_by_placeholder("Policy section").fill("Demo safety")
    page.locator("input[type=date]").fill("2026-01-01")
    button(page,"Index document").click()
    expect(page.get_by_text("Indexed",exact=True)).to_be_visible()
    button(page,"Index document").click()
    expect(page.get_by_text("Already indexed")).to_be_visible()
    page.get_by_role("tab",name="Search",exact=True).click()
    page.get_by_label("Search mode").select_option("vector")
    page.get_by_placeholder("Find a policy",exact=False).fill("fictional onboarding safety checklist")
    button(page,"Search").click()
    expect(page.locator(".passage").filter(has_text="onerror").first).to_be_visible()
    assert not page.locator(".passage img").count()
    print("Models, PDF, search and ingestion passed",flush=True)
    stream(page)
    nav(page,"System status")
    expect(page.get_by_text("Qdrant knowledge index")).to_be_visible()
    with ctx.expect_page() as event:
        page.get_by_role("link",name="Reviewer sign-in in new tab").click()
    rev=event.value
    record(rev)
    rev.wait_for_load_state()
    expect(rev.locator("#credential")).to_be_empty()
    sign(rev,"reviewer")
    nav(page,"Operations agent")
    button(page,"CRM follow-up").click()
    button(page,"Start execution").click()
    expect(page.get_by_text("pending",exact=True).first).to_be_visible()
    shot(page,"agent-pending")
    button(rev,"Refresh").click()
    stale=ctx.new_page()
    record(stale)
    stale.goto(url+"#reviewer")
    expect(stale.locator('#connect-btn .icon')).to_be_visible()
    sign(stale,"reviewer")
    button(stale,"Approve").click()
    button(rev,"Approve").click()
    shot(rev,"approval")
    confirm=button(rev,"Confirm approval")
    confirm.evaluate("b=>{b.click();b.click()}")
    expect(rev.get_by_text("Approved.",exact=False)).to_be_visible()
    expect(rev.locator(".feedback pre")).to_contain_text('"version": 1')
    button(stale,"Confirm approval").click()
    expect(stale.get_by_text("Conflict.",exact=False)).to_be_visible()
    expect(stale.get_by_text("No pending actions")).to_be_visible()
    stale.close()
    button(page,"Refresh status").click()
    button(page,"Resume execution").click()
    expect(page.get_by_text("Execution summary")).to_be_visible()
    shot(page,"agent-complete")
    page.set_viewport_size(dict(width=390,height=844))
    shot(page,"agent-mobile")
    page.set_viewport_size(dict(width=1440,height=960))
    button(page,"New objective").click()
    button(page,"Mock send").click()
    button(page,"Start execution").click()
    expect(page.get_by_text("pending",exact=True).first).to_be_visible()
    button(rev,"Refresh").click()
    button(rev,"Reject").click()
    button(rev,"Confirm rejection").click()
    expect(rev.get_by_text("Rejected.",exact=False)).to_be_visible()
    button(page,"Refresh status").click()
    expect(page.get_by_text("cancelled",exact=True)).to_be_visible()
    assert not button(page,"Resume execution").count()
    rev.get_by_label("Action state").select_option("rejected")
    expect(rev.locator(".surface > .rowline > .pill")).to_have_text("rejected")
    rev.locator("summary").click()
    expect(rev.locator("details .payload")).to_be_visible()
    checks["cancelled"]=True
    no_storage(page);no_storage(rev)
    checks["storage_empty"]=True
    checks["status_conflict_recovered"]=True
    checks["chart_zoom"]=True
    rev.reload()
    expect(rev.locator("#credential")).to_be_empty()
    button(page,"Disconnect").click()
    expect(page.locator("#connect")).to_be_visible()
    print("SSE, restore, approval, resume, rejection and disconnect passed",flush=True)
    ctx.close()


def main():
    with Popen(["docker","exec","-i","-e","PYTHONPATH=/work","-e","OMP_NUM_THREADS=2",
        "-e","HF_HUB_OFFLINE=1","-e","TIKTOKEN_CACHE_DIR=/work/artifacts/tiktoken","yoho-p0-python",
        ".core/bin/python","-u","tests/phase7/fixture_server.py"],stdin=PIPE,stdout=PIPE,text=True) as server:
        server.stdin.write(json.dumps(args)+"\n")
        server.stdin.flush()
        try:
            line=server.stdout.readline()
            assert line.startswith("ready"),"Fixture startup failed"
            print("Fixture",line.strip(),flush=True)
            with relay(0,8765) as bridge, sync_playwright() as pw:
                Thread(target=bridge.serve_forever,daemon=True).start()
                browser=pw.chromium.launch(channel="chrome",headless=True)
                checks["browser"]=browser.version
                try:
                    walk(browser,"http://127.0.0.1:"+str(bridge.server_address[1])+"/")
                finally:
                    browser.close()
                    bridge.shutdown()
        finally:
            server.stdin.close()
            server.wait(timeout=40)
            receipt=server.stdout.readline()
            if receipt: checks.update(json.loads(receipt))
            print(json.dumps(checks),flush=True)
    if recovery:
        assert not checks["live_chat"] and not checks["outbox"] and not checks["crm_version"]
        Path("reports/browser_recovery.json").write_text(json.dumps(checks,indent=2)+"\n")
    elif not live:
        assert checks["crm_version"]==1 and checks["outbox"]==0 and checks["rejections"]==1
        CHECKS.write_text(json.dumps(checks,indent=2)+"\n")
    else:
        assert checks["live_chat"]


if __name__=="__main__":
    main()
