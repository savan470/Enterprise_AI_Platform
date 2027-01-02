import {api} from './api.js';
import {el,box,card,head,title,muted,button,icon,pill,notice,tag,placeholder,field,input,area,
  select,submit,examples,pair,usage,uuid,busy,jsonView,modal,task} from './ui.js';

const names={query_sales:'Sales query',hybrid_search:'Policy search',predict:'Prediction',
  external_fetch:'External task',draft_email:'Email draft',send_email:'Mock email',
  update_crm:'CRM update',summary_report:'Execution report',finish:'Finish',invalid:'Invalid selection'};
function stateBadge(state){
  return pill(state,['complete','approved','resumable'].includes(state)?'good':
    ['limited','pending','expired'].includes(state)?'warn':['failed','rejected','cancelled'].includes(state)?'bad':'info');
}
function proposal(a){
  return box('stack-tight',box('rowline',title(names[a.tool]),stateBadge(a.state)),
    pair('Action ID',tag(a.action_id)),pair('Run ID',tag(a.run_id)),
    pair('Expires',new Date(a.expires_at).toLocaleString()),jsonView(a.payload));
}
function timelineStep(s){
  let detail=s.outcome;
  try{detail=JSON.parse(s.outcome);}catch{/* Plain pending observation. */}
  const state=typeof detail==='string'?detail:detail.status;
  const i=state==='ok'?'check':state==='pending'||state==='awaiting review'?'clock':'info';
  return box('step',box('tile',icon(i)),box('stack-tight',
    box('rowline',el('strong',{},s.n+'. '+(names[s.tool]||s.tool)),tag(s.tool)),
    s.public_reason&&muted(s.public_reason),el('details',{},
      el('summary',{},state),jsonView(detail))));
}

export function agent(){
  const goal=area('Describe a business objective…',1500,5);
  const start=submit('Start execution','bot'),resume=button('Resume execution','arrow',()=>run(true),'primary');
  const refresh=submit('Refresh status','refresh'),runId=input('Enter run ID',{pattern:uuid,maxlength:36,'aria-label':'Run ID'});
  const output=card(),line=box('timeline'),details=box('stack-tight'),error=box('feedback');
  const currentState=box('rowline'),meter=box('stack-tight');
  let id=null,status='',locked=false,steps=0,charged;
  const another=button('New objective','plus',()=>{
    id=null;goal.value='';runId.value='';error.replaceChildren();reset();paint();
  });
  function reset(){
    status='';steps=0;charged=null;details.replaceChildren();line.replaceChildren();
  }
  function paint(){
    runId.disabled=locked;refresh.disabled=locked;goal.disabled=locked||!!id;
    start.disabled=locked||!!id;another.disabled=locked;
    samples.querySelectorAll('button').forEach(b=>b.disabled=goal.disabled);
    resume.hidden=status!=='resumable'||!id;
    resume.disabled=locked||resume.hidden;
    currentState.replaceChildren(title('Execution timeline'));
    meter.replaceChildren();
    if(!status){
      line.replaceChildren(placeholder('bot','Ready for an objective','Public actions and results will appear here.'));
      return;
    }
    currentState.append(stateBadge(status));
    if(id)meter.append(pair('Run ID',tag(id)));
    meter.append(pair('Decisions',steps+' / 15'));
    if(charged)meter.append(usage(charged));
  }
  function report(text){
    if(!text)return;
    const d=JSON.parse(text);
    details.append(title('Execution summary'),el('p',{},d.summary),
      pair('Objective',d.objective),pair('Completed',d.completed.join(', ')||'None'));
    for(const a of d.approvals)details.append(pair(names[a.tool],stateBadge(a.state)));
    if(d.remaining.length)details.append(notice(d.remaining.join(' · '),'warn'));
    for(const c of d.citations)details.append(tag(c));
    details.append(el('details',{},el('summary',{},'Full execution report'),jsonView(d)));
  }
  function reviewNote(){
    return notice('A reviewer must decide in a separate tab. Refresh the run after their decision.','warn');
  }
  async function inspect(){
    if(locked)return;
    locked=true;paint();busy(refresh,true);error.replaceChildren();
    try{
      const d=await api('/agent/runs/'+runId.value);
      if(id!==d.run_id)goal.value=d.report?JSON.parse(d.report).objective:'';
      reset();id=d.run_id;runId.value=id;status=d.state;steps=d.iterations;charged=d.usage;
      line.replaceChildren(...d.steps.map(timelineStep));
      if(!d.report)for(const a of d.approvals)details.append(box('stack-tight',pair(names[a.tool],stateBadge(a.state)),
        tag(a.action_id),a.receipt?jsonView(a.receipt):null));
      if(status==='pending')details.append(reviewNote());
      if(status==='resumable')details.append(notice('Approval recorded. You can now resume this run.','good'));
      report(d.report);
    }catch(e){error.replaceChildren(notice(e.message,'bad'));runId.value=id||'';}
    finally{locked=false;busy(refresh,false);paint();}
  }
  async function run(continuation){
    if(locked || (continuation ? status!=='resumable'||!id : !!id||!goal.value.trim()))return;
    if(continuation && runId.value!==id){error.replaceChildren(notice('Refresh the selected run first.','warn'));return;}
    const body=continuation?{run_id:id}:{goal:goal.value.trim()};
    if(!continuation)reset();
    error.replaceChildren();details.replaceChildren();status='running';locked=true;paint();
    busy(continuation?resume:start,true);
    try{
      await api('/agent/run',{body,timeout:480000,receive:(event,d)=>{
        if(event==='meta'){id=d.run_id;runId.value=id;}
        if(event==='step'){steps=d.n;line.append(timelineStep(d));}
        if(event==='usage')charged=d;
        if(event==='pending'){status='pending';details.append(reviewNote(),proposal(d));}
        if(event==='done'){status=d.status;report(d.report);}
        paint();
      }});
    }catch(e){
      status=id?'Check status':'';
      error.replaceChildren(notice(e.message+' Check the saved run before starting any new work.','bad'));
    }finally{busy(continuation?resume:start,false);locked=false;paint();}
  }
  const samples=examples({'Churn':'Check churn for telco:demo','Leave policy':'Retrieve the annual leave policy.',
    'Retail sales':'Analyze sales for retail:12347 from 2010-12-01 to 2011-12-09.',
    'Email draft':'Draft a retention email for demo-care.',
    'Mock send':'Send a mock retention email to demo-care.',
    'CRM follow-up':'Check churn for telco:demo and propose CRM review.'},goal);
  const controls=card(el('form',{class:'stack',onsubmit:e=>{e.preventDefault();run(false);}},
    field('Business objective',goal,'Use sanitized inputs and demo aliases.'),samples,start),
    el('hr'),title('Run status'),el('form',{class:'stack-tight',onsubmit:e=>{e.preventDefault();inspect();}},
    field('Run ID',runId),refresh),resume,error);
  output.append(currentState,meter,line,details);paint();
  return box('stack',head('Operations agent','Follow each decision and review proposed business effects.',another),
    box('duo agent',controls,output));
}

export function approvals(initial){
  const filter=select({pending:'Pending',approved:'Approved',rejected:'Rejected',expired:'Expired'},'Action state');
  const list=box('stack'),result=box('feedback'),error=box('feedback');
  const refresh=button('Refresh','refresh',load);
  let sending=false;
  function draw(data){
    list.replaceChildren();
    if(!data.actions.length)list.append(card(placeholder('shield','No '+filter.value+' actions','Refresh to check for changes.')));
    for(const a of data.actions) {
      const countdown=el('strong',{'data-expires':a.expires_at});
      const summary=el('details',{open:a.state==='pending'},el('summary',{},'View details'),proposal(a));
      const row=card(box('rowline',box('tools',icon('shield'),title(names[a.tool])),stateBadge(a.state)),
        muted('Run '+a.run_id),summary);
      if(a.state==='pending'){
        const yes=button('Approve','check',()=>confirm(a,'approve'),'primary');
        const no=button('Reject','close',()=>confirm(a,'reject'),'danger');
        row.append(box('rowline',countdown,box('tools',no,yes)));
      }
      list.append(row);
    }
    tick();
  }
  function tick(){
    for(const n of list.querySelectorAll('[data-expires]')){
      const s=Math.max(0,Math.ceil((Date.parse(n.dataset.expires)-Date.now())/1000));
      n.textContent=s?Math.floor(s/60)+':'+String(s%60).padStart(2,'0')+' remaining':'Expired · refresh status';
      if(!s)n.closest('.surface').querySelectorAll('button').forEach(b=>b.disabled=true);
    }
  }
  setInterval(tick,1000); // Client countdown only. Status refresh is explicit.
  async function load(){
    filter.disabled=true;error.replaceChildren();list.replaceChildren(muted('Checking actions…'));
    await task(refresh,error,async()=>draw(await api('/agent/actions?state='+filter.value)));
    if(error.childElementCount)list.replaceChildren();
    filter.disabled=false;
  }
  function confirm(a,decision){
    if(sending)return;
    const yes=decision==='approve',comment=area('Optional reviewer comment',240,2);comment.required=false;
    const commit=button(yes?'Confirm approval':'Confirm rejection',yes?'check':'close',async()=>{
      if(sending||commit.disabled)return;
      sending=true;busy(commit,true);d.querySelectorAll('button').forEach(b=>b.disabled=true);
      d.oncancel=e=>e.preventDefault();
      try {
        const data=await api('/agent/approve/'+a.action_id,{body:{decision,comment:comment.value.trim()||null}});
        result.replaceChildren(notice(data.state==='approved'?'Approved. The operator can refresh and resume this run.':
          'Rejected. The run was cancelled without executing the proposal.', 'good'));
        if(data.receipt)result.append(jsonView(data.receipt));
      }catch(e){
        result.replaceChildren(notice(e.status===409?'Conflict. The action expired, was decided already, or the CRM version changed. Refresh before proceeding.':
          e.message+' Verify the action state before retrying.','bad'));
      }finally{
        sending=false;d.oncancel=null;d.close();await load();
      }
    },yes?'primary':'danger');
    const d=modal(yes?'Approve operation?':'Reject operation?',proposal(a),
      notice(yes?'Approval immediately executes this simulated business operation.':'Rejection cancels the run and prevents this operation.','warn'),
      field('Reviewer comment',comment),box('tools',button('Cancel',null,()=>d.close()),commit));
  }
  filter.onchange=()=>{result.replaceChildren();load();};draw(initial);
  return box('stack',head('Approval center','Review simulated operations. Each proposal expires after ten minutes.',filter,refresh),result,error,list);
}
