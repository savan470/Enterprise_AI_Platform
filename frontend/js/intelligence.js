import {api} from './api.js';
import {el,box,card,head,title,muted,button,smallBtn,pill,notice,tag,placeholder,field,input,area,select,
  submit,form,tabs,examples,uploader,pair,money} from './ui.js';

const meter=(n,max)=>el('progress',{value:n,max,'aria-label':'Score'});
export function customers(){
  function panel(mode){
    const telco=mode==='churn',revenue=mode==='revenue';
    const id=input(telco?'telco:demo':'retail:12347',{pattern:telco?'telco:[a-zA-Z0-9_\\-]{1,74}':'retail:[1-9][0-9]{0,72}',maxlength:80});
    const month=select({'2011-11-01':'November 2011'},'Forecast month');
    const output=card(placeholder('users','Waiting for prediction','Enter an ID or try the verified example.'));
    const controls=form([title(telco?'Churn prediction':revenue?'Revenue forecast':'Customer segmentation'),
      field(telco?'Telco customer ID':'Retail customer ID',id),
      examples(telco?{'Use telco:demo':'telco:demo'}:{'Use retail:12347':'retail:12347'},id),
      revenue?field('Forecast month',month,'Historical forecast only. Training ends in October 2011.'):null],
      submit(telco?'Predict churn':revenue?'Predict revenue':'Find segment','spark'),async()=>{
        output.replaceChildren(muted('Scoring customer…'));
        try {
          const body={customer_id:id.value};
          if(revenue)body.month=month.value;
          const d=await api('/predict/'+mode,{body});
          output.replaceChildren(box('rowline',title('Prediction result'),tag(body.customer_id)));
          if(telco)output.append(box('score',(d.probability*100).toFixed(2)+'%'),muted('Churn probability'),
            meter(d.probability,1),pair('Threshold',(d.threshold*100).toFixed(1)+'%'),
            pair('Risk classification',pill(d.label?'At risk':'Below threshold',d.label?'warn':'good')));
          else if(revenue)output.append(box('score',money(d.gross_gbp)),muted('Predicted gross revenue · November 2011'));
          else output.append(box('score','Cluster '+d.cluster),pair('Customer profile',d.description),
            muted('Use this purchasing profile to group similar retail customers for review.'));
          output.append(pair('Model version',tag(d.model_version)));
        } catch(e) {output.replaceChildren(placeholder('users','No prediction','Check the customer and service status.'));throw e;}
      });
    return box('duo',card(controls),output);
  }
  return box('stack',head('Customer intelligence','Use Telco IDs for churn and retail IDs for purchasing patterns.'),
    tabs('customers',[['Churn prediction',panel('churn')],['Revenue prediction',panel('revenue')],['Segmentation',panel('segment')]]));
}

export function tickets(){
  const ticket=area('Paste a sanitized support request…',4000,9),count=muted('0 / 4,000');
  const blank=()=>placeholder('ticket','No analysis yet','Category, intent and rule-based signals will appear here.');
  const output=card(blank());
  ticket.oninput=()=>count.textContent=ticket.value.length+' / 4,000';
  const controls=form([title('Support request'),examples({
    'Refund':'Please refund my order.','Urgent issue':'Name: Demo User. Urgent refund of INR 500 by 2026-12-31.',
    'Delivery':'Where is my order? The package has not arrived.'},ticket),
    field('Ticket text',ticket),box('rowline',count,button('Clear',null,()=>{
        ticket.value='';ticket.oninput();controls.querySelector('.feedback').replaceChildren();
        output.replaceChildren(blank());ticket.focus();
    },'chip'))],submit('Analyze ticket','spark'),async()=>{
      output.replaceChildren(blank());
      const d=await api('/predict/ticket',{body:{text:ticket.value}});
      const table=el('table',{class:'table align-middle'},
        el('thead',{},el('tr',{},el('th',{},'Entity type'),el('th',{},'Safe value'))),
        el('tbody',{},d.entities.map(e=>el('tr',{},el('td',{},e.type),el('td',{},e.value)))));
      output.replaceChildren(title('Model predictions'),pair('Category',pill(d.category,'info')),pair('Intent',d.intent),
        pair('Model version',tag(d.model_version)),title('Rule-based signals'),
        pair('Priority',pill(d.priority,d.priority==='standard'?'neutral':'warn')),
        pair('Sentiment',pill(d.sentiment,d.sentiment==='negative'?'bad':d.sentiment==='positive'?'good':'neutral')),
        title('Extracted entities'),d.entities.length?table:muted('No entities detected.'));
    });
  return box('stack',head('Support tickets','Classify requests and inspect priority, sentiment and masked entities.'),box('duo',card(controls),output));
}

export function documents(){
  const kind=select({resume:'Résumé',evaluation:'Employee evaluation'},'Document type');
  const mode=select({text:'Plain text',pdf:'PDF file'},'Input format');
  const text=area('Paste sanitized document text…',12000,6);
  const typed=field('Document text',text,'Up to 12,000 characters.');
  const {file,zone}=uploader('.pdf');
  mode.onchange=()=>{
    zone.hidden=text.required=mode.value==='text';typed.hidden=file.required=!zone.hidden;
    file.disabled=zone.hidden;text.disabled=typed.hidden;
  };
  mode.onchange();
  const skill=input('Add a skill, then press Enter',{required:false,maxlength:80,'aria-label':'New skill'});
  const values=[],tags=box('examples');
  function draw(){
    skill.setCustomValidity('');
    tags.replaceChildren(...values.map((s,i)=>box('skill',s,smallBtn('Remove '+s,'close',()=>{values.splice(i,1);draw();}))));
  }
  function add(){
    const s=skill.value.trim();
    if(!s)return;
    if(values.length>=20){skill.setCustomValidity('Up to 20 skills.');skill.reportValidity();return;}
    if(!values.some(v=>v.toLowerCase()===s.toLowerCase()))values.push(s);
    skill.value='';draw();skill.focus();
  }
  skill.oninput=()=>skill.setCustomValidity('');
  skill.onkeydown=e=>{if(['Enter',','].includes(e.key)){e.preventDefault();add();}};
  const out=card(placeholder('file','Skill coverage','The assessment will show verified quotations and gaps.'));
  const controls=form([box('split',field('Document type',kind),field('Input format',mode)),typed,zone,
    box('stack-tight',el('strong',{},'Required skills'),box('tools',skill,button('Add','plus',add)),tags)],
    submit('Analyze document','spark'),async()=>{
      add();if(!values.length || skill.value.trim())throw new Error('Provide between 1 and 20 skills.');
      let body;
      if(file.required){
        body=new FormData();body.set('file',file.files[0]);body.set('kind',kind.value);
        body.set('required_skills',JSON.stringify(values));
      }else body={kind:kind.value,text:text.value,required_skills:values};
      out.replaceChildren(placeholder('file','Skill coverage','Waiting for a verified assessment.'));
      try {
        const d=await api('/analyze/document',{body});
        out.replaceChildren(title('Skill coverage'),box('score',d.suitability_score+' / 100'),meter(d.suitability_score,100),
          pair('Experience',d.attributes.experience_years==null?'Not stated':d.attributes.experience_years+' years'),
          pair('Identified skills',d.attributes.skills.join(', ')||'None'),
          pair('Strengths',d.strengths.join(', ')||'None'),pair('Missing skills',d.gaps.join(', ')||'None'),
          title('Evidence'),...d.evidence.map(e=>el('blockquote',{},el('strong',{},e.skill),' · “'+e.quote+'”')),
          muted(d.reasoning),notice('Human review required. Skill coverage alone cannot determine a hiring decision.','warn'));
      }catch(e){out.replaceChildren(notice('No assessment returned. Check the input or free-tier availability.','warn'));throw e;}
    });
  return box('stack',head('Document analyser','Assess required skills against explicit document evidence.'),
    notice('Use synthetic or sanitized material only. Analysis uses the configured Gemini provider and requires human review.','warn'),
    box('duo',card(controls),out));
}
