/* BPS1 application, including overlapping TargetCopy. No game assets. */
(function(root){
'use strict';
const MAX=0x2000000;
const table=Uint32Array.from({length:256},(_,n)=>{for(let k=0;k<8;k++)n=n&1?0xedb88320^(n>>>1):n>>>1;return n>>>0});
function crc32(bytes){let c=0xffffffff;for(const b of bytes)c=table[(c^b)&255]^(c>>>8);return (c^0xffffffff)>>>0}
function applyBps(source,patch){
 if(patch.length<19||String.fromCharCode(...patch.subarray(0,4))!=='BPS1')throw Error('Invalid BPS header');
 const end=patch.length-12, view=new DataView(patch.buffer,patch.byteOffset,patch.byteLength);
 if(crc32(patch.subarray(0,patch.length-4))!==view.getUint32(patch.length-4,true))throw Error('Patch CRC mismatch');
 if(crc32(source)!==view.getUint32(end,true))throw Error('Wrong source ROM CRC');
 let p=4;
 function number(){let value=0,scale=1;for(let i=0;i<10;i++){if(p>=end)throw Error('Truncated BPS');const n=patch[p++];value+=(n&127)*scale;if(!Number.isSafeInteger(value))throw Error('BPS integer overflow');if(n&128)return value;scale*=128;value+=scale}throw Error('BPS integer overflow')}
 const input=number(),size=number(),meta=number();
 if(input!==source.length||Math.max(size,input)>MAX||meta>0x100000||p+meta>end)throw Error('Invalid BPS size');
 p+=meta;const target=new Uint8Array(size);let out=0,srcRel=0,tgtRel=0;
 while(p<end&&out<size){const action=number(),kind=action%4,count=Math.floor(action/4)+1;if(out+count>size)throw Error('Target overflow');
  if(kind===0){if(out+count>source.length)throw Error('Source overflow');target.set(source.subarray(out,out+count),out);out+=count}
  else if(kind===1){if(p+count>end)throw Error('Literal overflow');target.set(patch.subarray(p,p+count),out);p+=count;out+=count}
  else{const n=number(),delta=Math.floor(n/2)*(n%2?-1:1);if(kind===2){srcRel+=delta;if(srcRel<0||srcRel+count>source.length)throw Error('Source copy overflow');target.set(source.subarray(srcRel,srcRel+count),out);srcRel+=count;out+=count}
   else{tgtRel+=delta;if(tgtRel<0||tgtRel>=out)throw Error('Invalid target copy');for(let i=0;i<count;i++)target[out++]=target[tgtRel++]}}
 }
 if(p!==end||out!==size||crc32(target)!==view.getUint32(end+4,true))throw Error('Target checksum/length mismatch');
 return target;
}
root.SS2BPS={applyBps,crc32};
})(globalThis);
