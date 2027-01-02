// Credentials are scoped to this module and this document's lifetime.
let key = '';
const active = new Set();
export function disconnect() {
  key = '';
  for (const c of active) c.abort();
}
export function authorize(value) { disconnect(); key = value; }

const messages = {
  400:'Check the request and try again.', 401:'Invalid application API key.',
  403:'This key does not have the required role.',404:'Record not found or inaccessible.',
  409:'The record has changed or this operation is no longer available. Refresh its status.',
  413:'Input exceeds the allowed size.',415:'Unsupported file or request format.',
  422:'Check the fields. Remove unsafe content and use a supported, readable file.',
  429:'Rate or provider quota limit reached. Wait before retrying.',
  500:'The service could not complete the request.',502:'The provider response was unavailable or invalid.',
  503:'A required service is unavailable. Check system status.',504:'The operation timed out.'
};
const codes = {NO_TEXT:'No extractable text. Use a text-layer PDF or paste plain text.',
  BUDGET_EXCEEDED:'The request exceeded its allowed budget. Check the run or shorten the input.',
  RATE_LIMITED:messages[429], UNAVAILABLE:messages[503], TIMEOUT:messages[504],
  UPSTREAM_ERROR:messages[502], INVALID_INPUT:messages[422]};
function failure(status, data, retry) {
  const reason = codes[data?.error?.code] || messages[status] || 'The request could not be completed.';
  const e = new Error(reason + (status === 429 && Number(retry)>0 ? ' Retry after '+Number(retry)+' s.' : ''));
  e.status = status;
  return e;
}

export async function readEvents(stream, receive) {
  const reader = stream.getReader(), decoder = new TextDecoder('utf-8',{fatal:true});
  let pending = '', last = 0, terminal = false;
  const invalid = () => { throw new Error('Incomplete or invalid event stream. Restore the saved record.'); };
  try {
    while (!terminal) {
      const {done,value} = await reader.read();
      pending += decoder.decode(value,{stream:!done});
      pending = pending.replace(/\r\n/g,'\n');
      let end;
      while ((end=pending.indexOf('\n\n')) !== -1) {
        const frame=pending.slice(0,end);
        pending=pending.slice(end+2);
        if (!frame.trim() || frame.startsWith(':')) continue;
        const fields=frame.split('\n');
        const field=k => fields.find(line=>line.startsWith(k+':'))?.slice(k.length+1).trimStart();
        const id=Number(field('id')), event=field('event');
        if (!Number.isInteger(id) || id<=last || terminal ||
            !['meta','delta','step','pending','usage','done','error'].includes(event)) invalid();
        let data;
        try { data=JSON.parse(field('data')); } catch { invalid(); }
        if (!data || typeof data!=='object' || (!last && !['meta','error'].includes(event))) invalid();
        last=id;
        if (event==='error') throw failure(0,data);
        receive(event,data);
        terminal=event==='pending' || event==='done';
      }
      if (done && !terminal || pending.length>2_000_000) invalid();
    }
  } finally {
    if (!terminal) await reader.cancel().catch(()=>{});
    reader.releaseLock();
  }
}

export async function api(path, {body,controller=new AbortController(),receive,timeout=receive?240000:60000}={}) {
  if (!key || !/^\/[a-z]/.test(path)) throw new Error('Connect to the workspace first.');
  const headers={'x-api-key':key,Accept:receive?'text/event-stream':'application/json'};
  const options={method:body===undefined?'GET':'POST',headers,signal:controller.signal,
    cache:'no-store',mode:'same-origin',redirect:'error',credentials:'omit'};
  if (body instanceof FormData) options.body=body;
  else if (body!==undefined) {
    headers['Content-Type']='application/json';
    options.body=JSON.stringify(body);
  }
  let timedOut=false;
  const timer=setTimeout(()=>{timedOut=true;controller.abort();},timeout);
  active.add(controller);
  try {
    const response=await fetch(path,options);
    if (!response.ok) throw failure(response.status,await response.json().catch(()=>null),response.headers.get('retry-after'));
    const mime=response.headers.get('content-type')?.split(';')[0];
    if (receive && mime==='text/event-stream' && response.body) return await readEvents(response.body,receive);
    if (!receive && mime==='application/json') {
      const result=await response.json();
      if (result && typeof result==='object' && !Array.isArray(result)) return result;
    }
    throw new Error('Unexpected response format.');
  } catch (e) {
    if (controller.signal.aborted) throw new Error(timedOut?'Request timed out. Check saved state.':'Stopped. Check saved state before continuing.');
    if (e instanceof TypeError || e instanceof SyntaxError) throw new Error('Connection interrupted or response invalid. Check the service.');
    throw e;
  } finally { clearTimeout(timer); active.delete(controller); }
}
