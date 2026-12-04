export const API_BASE=import.meta.env.VITE_API_URL||(import.meta.env.DEV?'http://127.0.0.1:8000':'');
export async function request(path,options={}){const response=await fetch(`${API_BASE}${path}`,{...options,headers:{'Content-Type':'application/json',...options.headers}});if(!response.ok){const body=await response.json().catch(()=>({detail:response.statusText}));throw new Error(body.detail||'Request failed')}return response.json()}
export const wsUrl=()=>API_BASE?API_BASE.replace(/^http/,'ws')+'/ws/detections':`${location.protocol==='https:'?'wss:':'ws:'}//${location.host}/ws/detections`;
