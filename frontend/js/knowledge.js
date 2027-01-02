import {api} from './api.js';
import {el,box,card,head,title,muted,button,smallBtn,icon,pill,notice,tag,placeholder,field,input,area,
  select,submit,form,tabs,uploader,pair,usage,uuid,busy,notify,task} from './ui.js';

export function knowledge(){
  const query=input('Find a policy, topic or reference code…',{maxlength:1000});
  const mode=select({hybrid:'Hybrid',vector:'Vector'},'Search mode');
  const k=input('4',{type:'number',min:1,max:10,value:4});
  const hyde=el('input',{type:'checkbox',class:'form-check-input'});
  mode.onchange=()=>{hyde.disabled=mode.value==='vector';if(hyde.disabled)hyde.checked=false;};
  const results=box('stack',card(placeholder('search','Search the corpus','Results include source, page and ranking score.')));
  const search=form([field('Search query',query),box('split',field('Mode',mode),field('Results (1–10)',k)),
    el('label',{class:'toggle'},hyde,'Use HyDE · extra Gemini request')],submit('Search','search'),async()=>{
      results.replaceChildren();
      const d=await api('/search',{body:{query:query.value,k:Number(k.value),mode:mode.value,hyde:hyde.checked}});
      const name={vector:'Cosine similarity',rrf:'Reciprocal rank fusion',cross_encoder:'Cross-encoder logit'}[d.ranking];
      results.append(box('rowline',title(d.hits.length+' results'),pill(d.degraded?'Degraded retrieval':name,d.degraded?'warn':'info')));
      if(!d.hits.length)results.append(card(placeholder('search','No matching evidence','Try a more specific question or keyword.')));
      for(const hit of d.hits)results.append(card(box('rowline',title(hit.filename),pill('Page '+hit.page)),
        muted(hit.section+' · Effective '+hit.date),el('p',{class:'passage'},hit.text),
        box('examples',tag(name+' '+hit.score.toFixed(4)),hit.rrf!=null?tag('RRF '+hit.rrf.toFixed(5)):null)));
    });
  const {file,zone}=uploader('.pdf,.docx,.csv,.txt');file.required=true;
  const section=input('Policy section',{maxlength:100}),date=input('',{type:'date'});
  const receipt=card(placeholder('upload','No file indexed','The document ID and chunk count will appear here.'));
  const ingest=form([title('Add a staff document'),zone,field('Section',section),field('Effective date',date),
    notice('Only upload reviewed, sanitized staff documents. Ingestion changes the shared index.','warn')],
    submit('Index document','upload'),async()=>{
      const body=new FormData();
      body.set('file',file.files[0]);body.set('section',section.value);body.set('date',date.value);
      receipt.replaceChildren(muted('Checking the selected file…'));
      try {
        const d=await api('/documents/ingest',{body,timeout:180000});
        receipt.replaceChildren(title('Ingestion result'),pill(d.duplicate?'Already indexed':'Indexed','good'),
          pair('Document ID',tag(d.document_id)),pair('Chunks',d.chunks),pair('Duplicate',d.duplicate?'Yes':'No'));
      }catch(e){receipt.replaceChildren(muted('No receipt returned. Check before resubmitting.'));throw e;}
    });
  return box('stack',head('Knowledge base','Find ranked evidence or index a reviewed staff document.'),
    tabs('knowledge',[['Search',box('duo',card(search),results)],['Ingest document',box('duo',card(ingest),receipt)]]));
}

function cited(text){
  const output=box('message-text');
  for (const part of text.split(/(\[Source: [^\]\n]+, Page \d+\])/g))
    output.append(part.startsWith('[Source: ')?el('span',{class:'citation'},part):part);
  return output;
}
function bubble(role,text,complete=true){
  const body=box('bubble-body',cited(text));
  const row=box('message '+role,box('tile',icon(role==='user'?'users':'spark')),body);
  if(!complete)body.append(pill('Incomplete','warn'));
  if(role==='assistant' && text)body.append(smallBtn('Copy response','copy',async()=>{
    try{await navigator.clipboard.writeText(text);notify('Response copied');}
    catch{notify('Clipboard unavailable. Select the response to copy it.');}
  }));
  return row;
}

export function chat(){
  const messages=box('messages'),status=box('stream-status'),stats=box('usage'),error=box('feedback');
  messages.setAttribute('aria-live','polite');
  const question=area('Ask about an enterprise policy…',2000,2);
  question.setAttribute('aria-label','Message');
  const session=input('Enter a session ID',{pattern:uuid,'aria-label':'Session ID',maxlength:36});
  let current=null,controller;
  const send=submit('Send','send');
  const stop=button('Stop','stop',()=>controller?.abort());
  const reset=button('New conversation','plus',start);
  const restore=submit('Restore','refresh');
  const copyId=smallBtn('Copy session ID','copy',async()=>{
    try{await navigator.clipboard.writeText(session.value);notify('Session ID copied');}
    catch{session.select();}
  });
  const suggestions=['How much annual leave do full-time staff receive?',
    'How many unused leave days can I carry forward?','What is the critical outage acknowledgement time?',
    'What are the standard invoice payment terms?'];
  function start(){
    current=null;session.value='';question.value='';
    status.replaceChildren();error.replaceChildren();stats.replaceChildren();
    messages.replaceChildren(box('welcome',box('tile',icon('spark')),title('Ask the knowledge assistant'),
      muted('Answers use indexed staff documents. Select a question or write your own.'),
      box('suggestions',suggestions.map(t=>button(t,'chat',()=>{question.value=t;question.focus();},'suggestion')))));
  }
  function lock(on){
    for(const b of [reset,restore,session,question,send])b.disabled=on;
    stop.hidden=!controller;send.hidden=!!controller;
  }
  function bottom(){messages.scrollTop=messages.scrollHeight;}
  const restoreForm=el('form',{class:'tools restore',onsubmit:async e=>{
    e.preventDefault();if(restore.disabled)return;
    const sid=session.value;
    error.replaceChildren();lock(true);busy(restore,true);
    try{
      const d=await api('/sessions/'+sid+'/messages?limit=100');
      messages.replaceChildren(...d.messages.map(m=>bubble(m.role,m.content,m.complete)));
      current=sid;status.replaceChildren(pill('Restored','good'));stats.replaceChildren();bottom();
    }catch(err){error.replaceChildren(notice(err.message,'bad'));session.value=current||'';}
    finally{lock(false);busy(restore,false);}
  }},session,copyId,restore);
  const composer=el('form',{class:'composer',onsubmit:async e=>{
    e.preventDefault();
    const text=question.value.trim();
    if(!text || controller)return;
    if(current && session.value!==current){error.replaceChildren(notice('Restore this session or start a new conversation.','warn'));return;}
    if(!current)messages.replaceChildren();
    const pending=bubble('assistant','Searching staff documents…');
    messages.append(bubble('user',text),pending);bottom();
    question.value='';error.replaceChildren();stats.replaceChildren();
    controller=new AbortController();lock(true);
    status.replaceChildren(pill('Streaming','info'));
    let answer='';
    try{
      const body={message:text};if(current)body.session_id=current;
      await api('/chat',{body,controller,receive:(name,d)=>{
        if(name==='meta'){current=d.session_id;session.value=current;}
        if(name==='delta'){answer+=d.text;pending.querySelector('.message-text').replaceWith(cited(answer));bottom();}
        if(name==='usage')stats.replaceChildren(usage(d));
        if(name==='done'){
          pending.replaceWith(bubble('assistant',answer,d.status==='complete'));
          status.replaceChildren(pill(d.status,d.status==='complete'?'good':'warn'));
        }
      }});
    }catch(err){
      pending.replaceWith(bubble('assistant',answer,false));status.replaceChildren(pill('Interrupted','warn'));
      error.replaceChildren(notice(err.message,'bad'),button('Retry question','refresh',()=>{
        question.value=text;question.focus();error.replaceChildren();
      },'chip'));
    }finally{controller=null;lock(false);question.focus({preventScroll:true});bottom();}
  }},question,send,stop);
  question.onkeydown=e=>{
    if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();composer.requestSubmit();}
  };
  start();lock(false);
  return box('stack',head('AI assistant','Chat with your staff knowledge base.',reset),
    box('surface chat-shell',box('rowline',restoreForm,status),messages,error,stats,composer,
      muted('Enter to send · Shift + Enter for a new line. Verify citations before acting.')));
}
