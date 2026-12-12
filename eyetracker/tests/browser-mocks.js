const checks=[];
function assert(test,message){if(!test)throw Error(message);checks.push(message);}
let now=1000;
const elements=new Map();
function element(id){if(!elements.has(id))elements.set(id,{id,hidden:false,disabled:false,textContent:'',value:id==='smoothing'?'55':'',checked:true,style:{},classList:{add(){},remove(){},toggle(){}},clientWidth:248,children:[],listeners:{},addEventListener(n,f){this.listeners[n]=f;},append(x){this.children.push(x);},focus(){},remove(){},removeAttribute(){},getBoundingClientRect(){return{left:300,top:200,right:1100,bottom:700,width:800,height:500};},getContext(){return{clearRect(){},fillRect(){},createRadialGradient(){return{addColorStop(){}}}}},width:800,height:500});return elements.get(id);}
const document={getElementById:element,querySelector(){return null;},querySelectorAll(){return[];},addEventListener(){},createElement:element,body:{classList:{add(){},remove(){}}},head:{append(){}}};
const window={isSecureContext:true,addEventListener(){}};
const navigator={mediaDevices:{getUserMedia(){}}};
const performance={now:()=>now};
const innerWidth=1200,innerHeight=800,devicePixelRatio=1;
const ResizeObserver=class{observe(){}};
const setInterval=()=>0;
const setTimeout=(fn)=>{fn();return 0;};
const clearTimeout=()=>{};
