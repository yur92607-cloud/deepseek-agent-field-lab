const vm=require('vm'),fs=require('fs'),assert=require('assert/strict')
const html=fs.readFileSync('docs/index.html','utf8')
const js=html.split('<script>')[1].split('</script>')[0]
const stub={}
const document={getElementById(id){return (stub[id]??={value:'',checked:false,children:Array.from({length:10},()=>({scrollIntoView(){}})),querySelectorAll:()=>[]})}}
const c={document,console,window:{scrollTo(){},addEventListener(){}},location:{hash:''},history:{replaceState(){}},assert}
vm.createContext(c);vm.runInContext(js,c)
vm.runInContext(String.raw`
function valid(s){assert(!/undefined|NaN|\[object Object\]/.test(s),s.slice(0,140));assert(s.length>5)}
for(let j=0;j<8;j++){go(j);valid(app.innerHTML)}
for(group=0;group<5;group++)for(idx=0;idx<sets[group].length;idx++){cases();valid(el('detail').innerHTML)}
for(sq=0;sq<12;sq++)for(st=0;st<4;st++){sql();valid(app.innerHTML)}
for(hid=0;hid<32;hid++){merchant();valid(app.innerHTML)}
for(let j=0;j<4;j++){guard(j);valid(el('auth').innerHTML)}
el('payload').value='1A 2C 3B 3D 5E';validateIDs();assert(el('verdict').innerHTML.includes('缺少 4 号，重复 3 号'))
el('payload').value='1A 2C 3B 4D 5E';validateIDs();assert(el('verdict').innerHTML.includes('编号完整'))
defs.forEach(([l,v],i)=>{el('v'+i).value=String(v)});el('price').value=0;calc();assert(el('calc').innerHTML.includes('9,478'));assert(el('calc').innerHTML.includes('2,405'));assert(el('calc').innerHTML.includes('4.16%'));el('v6').value='5';calc();assert(el('calc').innerHTML.includes('-2,522'))
console.log('OK: 8 tabs + 120 task details + 48 SQL views + 32 cases + role, IDs, ROI')
`,c)
