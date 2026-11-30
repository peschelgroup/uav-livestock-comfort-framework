import {loadPyodide} from 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs';
let ready=(async()=>{
  const py=await loadPyodide();
  for(const name of ['controller.py','runner.py']){
    const response=await fetch(new URL(name+'?v=2',import.meta.url),{cache:'no-cache'});
    if(!response.ok)throw new Error(`Could not load ${name}`);
    py.FS.writeFile(name,await response.text());
  }
  py.runPython('from runner import run_demo');
  return py;
})();
ready.then(()=>postMessage({type:'ready'})).catch(e=>postMessage({type:'error',error:String(e)}));
self.onmessage=async({data})=>{
  try{
    const py=await ready;
    py.globals.set('demo_payload',JSON.stringify(data.options));
    const result=JSON.parse(py.runPython('run_demo(demo_payload)'));
    postMessage({type:'result',id:data.id,result});
  }catch(e){postMessage({type:'error',id:data.id,error:String(e)});}
};
