export const $=s=>document.querySelector(s);
export const money=n=>Number(n).toLocaleString('en-GB',{style:'currency',currency:'GBP'});
export const count=n=>Number(n).toLocaleString('en-GB');
export const uuid='[a-fA-F0-9]{8}-(?:[a-fA-F0-9]{4}-){3}[a-fA-F0-9]{12}';
export function el(tag, props={}, ...children) {
  const node=document.createElement(tag);
  for (const [k,v] of Object.entries(props)) {
    if (v===undefined || v===null || v===false) continue;
    if (k.startsWith('on')) node.addEventListener(k.slice(2),v);
    else node.setAttribute(k,v===true?'':String(v));
  }
  node.append(...children.flat(Infinity).filter(i=>i!=null && i!==false));
  return node;
}
export function icon(name) {
  const ns='http://www.w3.org/2000/svg', svg=document.createElementNS(ns,'svg'), use=document.createElementNS(ns,'use');
  svg.setAttribute('class','icon'); svg.setAttribute('aria-hidden','true');
  use.setAttribute('href','/static/assets/icons.svg#'+name);svg.append(use);return svg;
}
export const box=(cls,...kids)=>el('div',{class:cls},...kids);
export const card=(...kids)=>el('section',{class:'surface'},...kids);
export const title=t=>el('h2',{},t);
export const muted=t=>el('p',{class:'sub'},t);
export const button=(label,i,onclick,kind='light',props={})=>el('button',
  {class:'btn btn-'+kind,type:'button',onclick,...props},i?icon(i):null,label);
export const smallBtn=(label,i,fn)=>button('',i,fn,'icon',{'aria-label':label,title:label});
export const field=(label,control,hint)=>el('label',{class:'field'},el('span',{},label),control,hint&&el('small',{},hint));
export const input=(placeholder,props={})=>el('input',{class:'form-control',placeholder,required:true,...props});
export const area=(placeholder,limit,rows=5)=>el('textarea',{class:'form-control',rows,required:true,maxlength:limit,placeholder});
export const select=(values,label)=>el('select',{class:'form-select','aria-label':label},Object.entries(values).map(
  ([value,name])=>el('option',{value},name)));
export const submit=(label,i='arrow')=>button(label,i,null,'primary',{type:'submit'});
export const notice=(msg,kind='info')=>box('notice '+kind,icon('info'),el('span',{},msg));
export const pill=(value,tone='neutral')=>el('span',{class:'pill '+tone},value);
export const tag=v=>el('code',{},v);
export const placeholder=(i,label,hint)=>box('empty',box('tile',icon(i)),el('strong',{},label),muted(hint));
export const head=(name,sub,...tools)=>box('page-head',box('',el('h1',{},name),muted(sub)),box('tools',...tools));
export const pair=(name,value)=>box('pair',el('span',{},name),el('strong',{},value??'Unavailable'));
export const jsonView=data=>el('pre',{class:'payload'},JSON.stringify(data,null,2));
export const usage=u=>u?muted(count(u.input_tokens)+' input · '+count(u.output_tokens)+' output tokens · USD '+
  Number(u.cost_usd).toFixed(2)+(u.estimated?' · estimated':'')):null;
export function notify(text) {
  const n=box('pop',icon('check'),text);
  $('#notifications').append(n);setTimeout(()=>n.remove(),3500);
}
export function modal(name,...items) {
  const d=$('#modal');
  d.replaceChildren(box('rowline',el('h2',{id:'dialog-title'},name),smallBtn('Close','close',()=>d.close())),...items);
  d.showModal();return d;
}
export function busy(btn,on) {
  if (!btn) return;
  btn.disabled=on;
  btn.classList.toggle('waiting',on);
  btn.setAttribute('aria-busy',String(on));
}
export async function task(btn,target,fn) {
  if (btn?.disabled) return;
  busy(btn,true);
  try { await fn(); }
  catch(e) {target.replaceChildren(notice(e.message,'bad'));}
  finally {busy(btn,false);}
}
export function form(children,btn,fn) {
  const error=box('feedback');error.setAttribute('role','alert');
  return el('form',{class:'stack',onsubmit:e=>{
    e.preventDefault();error.replaceChildren();task(btn,error,fn);
  }},children,error,btn);
}
export function tabs(group,items) {
  const nav=el('div',{class:'nav nav-tabs',role:'tablist'}),panels=box('tab-content');
  items.forEach(([name,body],i)=>{
    const id=group+'-'+i;
    nav.append(button(name,null,null,'tab',{class:'nav-link'+(i?'':' active'),id:id+'-tab',role:'tab',
      'data-bs-toggle':'tab','data-bs-target':'#'+id,'aria-controls':id,'aria-selected':String(!i)}));
    panels.append(el('div',{id,class:'tab-pane'+(i?'':' active show'),role:'tabpanel','aria-labelledby':id+'-tab'},body));
  });
  return box('tabs',nav,panels);
}
export function examples(values,control) {
  return box('examples',Object.entries(values).map(([label,val])=>button(label,null,()=>{
    control.value=val;control.dispatchEvent(new Event('input'));control.focus();
  },'chip')));
}
export function uploader(types) {
  const file=el('input',{type:'file',accept:types,'aria-label':'Choose file',class:'file-input'});
  const caption=el('strong',{},'Choose a file or drop it here');
  const hint=muted(types+' · 5 MiB maximum');
  const zone=el('label',{class:'drop'},icon('upload'),caption,hint,file);
  function update() {
    const f=file.files[0];
    caption.textContent=f?f.name:'Choose a file or drop it here';
    const bad=f && (!types.split(',').includes('.'+f.name.split('.').pop().toLowerCase()) || !f.size || f.size>5242880);
    file.setCustomValidity(bad?'Choose a supported file between 1 byte and 5 MiB.':'');
    hint.textContent=bad?file.validationMessage:f?count(f.size)+' bytes':types+' · 5 MiB maximum';
    hint.classList.toggle('text-danger',Boolean(bad));
  }
  file.onchange=update;
  zone.ondragover=e=>{e.preventDefault();zone.classList.add('hovering');};
  zone.ondragleave=()=>zone.classList.remove('hovering');
  zone.ondrop=e=>{
    e.preventDefault();zone.classList.remove('hovering');
    if (e.dataTransfer.files.length===1) {file.files=e.dataTransfer.files;update();}
  };
  return {file,zone};
}
