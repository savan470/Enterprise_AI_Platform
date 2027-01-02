import {api,authorize,disconnect} from './js/api.js';
import {$,el,icon,box,card,head,title,muted,button,smallBtn,busy,pill,notice,modal,task,count,money,notify} from './js/ui.js';
import {customers,tickets,documents} from './js/intelligence.js';
import {knowledge,chat} from './js/knowledge.js';
import {agent,approvals} from './js/operations.js';

const login=$('#login'), workspace=$('#workspace'), main=$('#content');
const sections={
  overview:['Overview','grid',overview],customers:['Customer intelligence','users',customers],
  tickets:['Support tickets','ticket',tickets],documents:['Document analyser','file',documents],
  knowledge:['Knowledge base','book',knowledge],chat:['AI assistant','spark',chat],
  agent:['Operations agent','bot',agent], approvals:['Approval center','shield',approvals],
  status:['System status','activity',system]
};
let role,health,initial,retail;
const pages=new Map(),links=new Map();
const narrow=matchMedia('(max-width: 900px)');
function drawer(open) {
  workspace.classList.toggle('open',open);
  $('#shade').hidden=!open;
  $('#sidebar').inert=narrow.matches&&!open;
  $('.main-area').inert=open;
  $('#toggle')?.setAttribute('aria-expanded',String(narrow.matches?open:!workspace.classList.contains('compact')));
  if(open) $('#nav button').focus();
}
function go(id) {
  if(!links.has(id))return;
  drawer(false);
  for(const [key,node] of links) {
    if(key===id)node.setAttribute('aria-current','page');else node.removeAttribute('aria-current');
  }
  if(!pages.has(id))pages.set(id,sections[id][2](initial));
  else if(id==='status')pages.set(id,system());
  main.replaceChildren(pages.get(id));
  $('#crumb').textContent=sections[id][0];
  document.title=sections[id][0]+' · Enterprise AI Platform';
  main.focus({preventScroll:true});window.scrollTo(0,0);
}
function nav(id,parent=$('#nav')) {
  const [name,i]=sections[id];
  const b=button(null,i,()=>go(id),'nav',{title:name,'aria-label':name});
  b.append(el('span',{},name));parent.append(b);links.set(id,b);
}
function badge() {
  const ok=health.status==='ok';
  return button(ok?'System healthy':'System degraded',null,()=>go('status'),'health',
    {id:'health',class:'btn health '+(ok?'good':'warn')});
}
function shell() {
  const menu=$('#nav'),util=$('#utility');
  if(role==='Operator') {
    menu.append(el('small',{},'Workspace'));nav('overview');nav('customers');nav('tickets');nav('documents');
    menu.append(el('small',{},'Knowledge'));nav('knowledge');nav('chat');
    menu.append(el('small',{},'Automation'));nav('agent');
    menu.append(el('a',{href:'/#reviewer',target:'_blank',rel:'noopener noreferrer',class:'btn btn-nav',
      'aria-label':'Reviewer sign-in in new tab',title:'Reviewer sign-in'},icon('shield'),el('span',{},'Reviewer sign-in'),icon('external')));
  } else {menu.append(el('small',{},'Review'));nav('approvals');}
  nav('status',util);
  util.append(button(el('span',{},'Disconnect'),'exit',logout,'nav',{title:'Disconnect','aria-label':'Disconnect'}));
  const toggle=button('', 'panel',()=>{
    if(narrow.matches)drawer(true);
    else {workspace.classList.toggle('compact');drawer(false);}
  },'icon',{id:'toggle',title:'Toggle navigation','aria-label':'Toggle navigation','aria-controls':'sidebar'});
  $('#topbar').replaceChildren(toggle,box('crumb','Workspace',icon('right'),el('strong',{id:'crumb'})),
    badge(),box('role',box('avatar',role.slice(0,2).toUpperCase()),role));
  go(role==='Operator'?'overview':'approvals');
}
function logout() {
  disconnect();
  if($('#modal').open)$('#modal').close();
  location.reload();
}
window.addEventListener('pagehide',()=>{ disconnect();login.reset();workspace.hidden=true;main.replaceChildren(); });
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload();});
$('#shade').onclick=()=>{drawer(false);$('#toggle').focus();};
narrow.addEventListener('change',()=>drawer(false));
document.addEventListener('keydown',e=>{
  if(e.key==='Escape' && workspace.classList.contains('open'))$('#shade').click();
});
if(location.hash==='#reviewer')login.elements.role.value='reviewer';
$('#connect-btn').append(icon('arrow'));
login.onsubmit=async e=>{
  e.preventDefault();
  const submit=$('#connect-btn'), error=$('#login-error');
  if(submit.disabled)return;
  role=login.elements.role.value==='reviewer'?'Reviewer':'Operator';
  error.replaceChildren();busy(submit,true);
  const credential=$('#credential');
  authorize(credential.value.trim());credential.value='';
  try {
    health=await api('/health');
    initial=await api(role==='Operator'?'/analytics':'/agent/actions');
    if(role==='Operator')retail=await api('/analytics?source=retail').catch(()=>null);
    $('#connect').hidden=true;workspace.hidden=false;shell();
  } catch(err) {
    disconnect();error.replaceChildren(notice(err.message,'bad'));credential.focus();
  } finally {busy(submit,false);}
};
const labels={monthly:'Monthly gross sales',contract:'Churn by contract',tenure:'Customer tenure',
  charges:'Tenure vs monthly charges',categories:'Ticket categories'};
function overview(data) {
  let displayed='all';
  const filter=selectSource(),content=box('stack'),error=box('feedback');
  const refresh=button('Refresh','refresh',()=>load());
  function selectSource(){
    return el('select',{class:'form-select','aria-label':'Analytics source'},
      el('option',{value:'all'},'All sources'),el('option',{value:'retail'},'Retail'),el('option',{value:'telco'},'Telco'));
  }
  function draw(d) {
    const metrics=box('metrics');
    const add=(label,i,tone,value,hint)=>metrics.append(box('surface metric',
      box('metric-label',box('tile '+tone,icon(i)),label),el('strong',{},value),muted(hint)));
    add(filter.value==='all'?'Total customers':filter.selectedOptions[0].text+' customers','users','violet',
      count(d.customers),filter.value==='all' && retail?count(retail.customers)+' retail customers':'Source records');
    if(d.gross_gbp!=null)add('Gross sales','pound','mint',money(d.gross_gbp),'Online retail · GBP');
    if(d.tickets!=null)add('Support tickets','ticket','blue',count(d.tickets),'Support dataset');
    if(d.employees!=null)add('Employees','brief','orange',count(d.employees),'HR dataset');
    const charts=box('charts');
    for(const id of d.charts) {
      const src='data:image/png;base64,'+d.chart_png_base64[id],name=labels[id];
      const image=()=>el('img',{src,alt:name+' chart',loading:'eager'});
      const expand=()=>{
        const viewer=box('chart-view',image());
        const zoom=button('Actual size','expand',()=>{
          const original=viewer.classList.toggle('original');
          zoom.replaceChildren(icon('expand'),original?'Fit to window':'Actual size');
          zoom.setAttribute('aria-pressed',String(original));
        });
        modal(name,viewer,zoom);
      };
      charts.append(box('surface chart',box('rowline',title(name),smallBtn('Expand '+name,'expand',expand)),
        el('button',{class:'graphic','aria-label':'View '+name,onclick:expand},image())));
    }
    const quick=box('quick');
    for(const id of ['customers','tickets','documents','chat','agent']) {
      const [name,i]=sections[id];
      quick.append(el('button',{onclick:()=>go(id)},icon(i),name,icon('right')));
    }
    content.replaceChildren(metrics,box('shortcuts',title('Quick access'),quick),charts);
  }
  function load(){
    filter.disabled=true;error.replaceChildren();
    task(refresh,error,async()=>{
      const result=await api('/analytics?source='+filter.value);
      if(filter.value==='retail')retail=result;
      draw(result);displayed=filter.value;
    }).finally(()=>{filter.value=displayed;filter.disabled=false;});
  }
  filter.onchange=load;draw(data);
  return box('stack',head('Overview','Customer, sales and workforce insights across your datasets.',filter,refresh),error,content);
}
function system(){
  const panel=card(),err=box('feedback');
  function draw(){
    panel.replaceChildren(title('Service readiness'));
    for(const [name,value] of [['FastAPI',health.status],['PostgreSQL',health.db],['Prediction models',health.models],
      ['Qdrant knowledge index',health.index],['Gemini',health.llm]]) {
      panel.append(box('service',name,pill(value,['ready','ok'].includes(value)?'good':value==='configured'?'info':'warn')));
    }
    panel.append(muted('Configured indicates local settings are present. Provider quota and separate ticket model readiness are not reported.'));
  }
  const b=button('Check again','refresh',()=>task(b,err,async()=>{
    err.replaceChildren();health=await api('/health');$('#health').replaceWith(badge());draw();notify('Status refreshed');
  }));
  draw();
  return box('stack',head('System status','Last verified service response.',b),err,panel);
}
