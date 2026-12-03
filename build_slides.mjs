import fs from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { Presentation, PresentationFile } from '@oai/artifact-tool';

const here = fileURLToPath(new URL('.', import.meta.url));
const outDir = `${here}submission/deck_rendered/`;
const outPptx = `${here}submission/Timing_Analysis_on_MIPS32_Presentation.pptx`;
await fs.mkdir(outDir, {recursive:true});
const p = Presentation.create({slideSize:{width:1280,height:720}});
const navy='#15384F', blue='#2878B8', ink='#17212B', muted='#5B6872', pale='#F3F6F8', gold='#CC8B39';
function box(slide,text,left,top,width,height,size=22,color=ink,bold=false){
  const s=slide.shapes.add({geometry:'textbox',position:{left,top,width,height},fill:'none',line:{style:'solid',fill:'none',width:0}});
  s.text=text; s.text.style={fontSize:`${size}pt`,fontFamily:'Aptos',color,bold}; return s;
}
function rect(slide,left,top,width,height,fill,line=fill){return slide.shapes.add({geometry:'rect',position:{left,top,width,height},fill,line:{style:'solid',fill:line,width:1}})}
function title(slide,t,sub=''){box(slide,t,64,42,1150,56,29,navy,true); if(sub)box(slide,sub,66,98,1140,30,14,muted,false); rect(slide,64,132,1152,2,blue,blue)}
function footer(slide,n){box(slide,'Timing Analysis on MIPS32',64,684,400,20,10,muted);box(slide,String(n),1170,684,40,20,10,muted,false)}
function bullets(slide,items,left,top,width,size=21,line=38){items.forEach((x,i)=>{box(slide,'•',left,top+i*line,24,28,size,blue,true);box(slide,x,left+28,top+i*line,width-28,32,size,ink,false)})}
// 1
{const s=p.slides.add(); s.background.fill='#FFFFFF'; box(s,'Timing Analysis on MIPS32',86,170,1100,90,44,navy,true); box(s,'Cache-based AES key recovery from CPU timing traces',90,275,1000,42,24,muted); box(s,'Research project final examination',90,340,800,32,18,blue,true); box(s,'Alex Leal Rogers\n[Add remaining full group-member names]',90,500,650,62,18,ink);}
// 2
{const s=p.slides.add(); title(s,'Data and measurement','Three archives, each with 1,048,576 traces');
 const rows=[['t00','Training','6,242–114,356','k and k0–k10'],['t01','Training','6,322–125,476','k and k0–k10'],['t11_blind','Assigned blind','6,273–146,323','zero placeholders']];
 rows.forEach((r,i)=>{const y=190+i*86; rect(s,80,y,1120,62,i%2?pale:'#FFFFFF','#D9D9D9'); [r[0],r[1],r[2]+' cycles',r[3]].forEach((v,j)=>box(s,v,100+[0,230,500,780][j],y+17,[180,220,250,360][j],30,18,j===0?blue:ink,j===0));});
 bullets(s,['pt and ct are 16-byte hexadecimal strings','t is encryption latency in CPU cycles around rijndaelEncrypt','Round-key expansion is outside the measured interval'],90,485,1060,19,36); footer(s,2);}
//3
{const s=p.slides.add(); title(s,'Where timing leakage enters AES','The measured implementation uses table lookups');
 box(s,'First round',90,180,290,36,23,blue,true); box(s,'index = plaintext byte XOR K0 byte',90,225,420,34,20,ink); rect(s,90,290,420,90,pale,'#D9D9D9'); box(s,'Te0  Te1  Te2  Te3',120,318,350,30,24,navy,true);
 box(s,'Final round',700,180,290,36,23,blue,true); box(s,'index = S⁻¹(ciphertext byte XOR K10 byte)',700,225,500,34,20,ink); rect(s,700,290,420,90,pale,'#D9D9D9'); box(s,'Te4 = S-box table',730,318,350,30,24,navy,true);
 box(s,'A 32-byte cache line holds eight four-byte table entries. The observable signal is therefore a cache-line group, not a direct byte value.',90,470,1040,70,22,ink,true); footer(s,3);}
//4
{const s=p.slides.add(); title(s,'Attack methods','Simple models established the baseline; pairwise final-round constraints supplied the breakthrough');
 const items=[['Difference of means','First-round line score for all 256 K0 guesses'],['Profiles and histograms','Fast/slow timing features and pooled distributions'],['DPA and neural models','Alternative leakage models retained for comparison'],['Expanded final round','120 pair factors over K10, threshold weighting, belief propagation']];
 items.forEach((r,i)=>{const y=170+i*100; box(s,`${i+1}`,90,y,40,40,25,blue,true); box(s,r[0],150,y,350,34,22,navy,true); box(s,r[1],520,y,640,36,19,ink); rect(s,150,y+50,1010,1,'#D9D9D9','#D9D9D9');}); footer(s,4);}
//5
{const s=p.slides.add(); title(s,'Training comparison','The stronger profile improved average ranks on both labeled datasets');
 const rows=[['Dataset','Baseline','Profile','Change'],['t00','111.0','96.0','15.0 better'],['t01','120.5','96.0','24.5 better']];
 rows.forEach((r,i)=>{const y=205+i*72; rect(s,90,y,700,56,i===0?navy:(i%2?pale:'#FFFFFF'),'#D9D9D9'); [r[0],r[1],r[2],r[3]].forEach((v,j)=>box(s,v,120+[0,210,370,530][j],y+15,[150,120,120,210][j],28,19,i===0?'#FFFFFF':(j===3?blue:ink),i===0||j===3));});
 box(s,'Lower rank is better',860,220,300,32,22,navy,true); bullets(s,['t00: 111.0 → 96.0','t01: 120.5 → 96.0','Neither method alone recovered a full key'],860,290,330,20,44); footer(s,5);}
//6
{const s=p.slides.add(); title(s,'Expanded final-round attack','Global pair constraints resolve the weak single-byte signal');
 bullets(s,['For each byte pair (i,j), test 65,536 candidate K10 pairs','Keep traces where the two inverse-S-box indices share a cache line','Use conditional mean timing as the pair cost','Keep the lowest 16 candidates with threshold weights','Combine all 120 pair factors with min-sum belief propagation'],92,180,1050,20,48);
 box(s,'K10 candidate → reverse AES-128 schedule → K0 master key',180,570,950,38,24,blue,true); footer(s,6);}
//7
{const s=p.slides.add(); title(s,'Validation on t00 and t01','The selected configuration recovered the known final-round key on both training sets');
 const vals=[['t00','1cd774a6ac3da23c63757c9515ea8f73','exact'],['t01','18e9e9a61cd3352f279ce348497c870c','exact']];
 vals.forEach((r,i)=>{const y=200+i*120; rect(s,90,y,1080,86,i%2?pale:'#FFFFFF','#D9D9D9'); box(s,r[0],120,y+25,100,30,22,blue,true); box(s,'K10 = '+r[1],250,y+25,700,30,20,ink); box(s,r[2],1010,y+25,110,30,20,blue,true);});
 box(s,'This training check selected the method before blind evaluation.',100,500,900,36,23,navy,true); footer(s,7);}
//8
{const s=p.slides.add(); title(s,'Blind result on t11','The recovered candidate passes an exhaustive AES check');
 box(s,'K10',110,200,150,32,22,muted,true); box(s,'30bfd5db843251e52c3d452e7522a7c2',300,198,760,36,23,navy,true);
 box(s,'K0 master key',110,285,180,32,22,muted,true); box(s,'ff418fff04b26dda29b32b5849a6f1b9',300,283,760,36,23,blue,true);
 rect(s,110,385,930,105,'#EAF4EA','#7EB77E'); box(s,'1,048,576 / 1,048,576 ciphertexts matched',155,417,850,40,28,'#1D5E2A',true);
 box(s,'All 11 round keys are saved in the report appendix and machine-readable JSON.',110,555,980,30,19,ink); footer(s,8);}
//9
{const s=p.slides.add(); title(s,'Challenges and limitations','Why simple timing scores were insufficient'); bullets(s,['Eight guesses share each first-round cache-line group','Cache alignment and cache-flush behavior are not specified','Noise and warm-cache effects weaken single-byte contrasts','DPA, neural, and histogram variants improved some ranks but failed to recover a full key','The expanded attack needs global optimization and careful filtering'],95,175,1050,20,49); footer(s,9);}
//10
{const s=p.slides.add(); title(s,'Conclusion','A timing-only final-round model recovered and verified the blind AES key');
 box(s,'The central finding',100,190,350,34,24,blue,true); box(s,'Pairwise cache-line collisions expose enough K10 structure to solve the global key problem when combined with threshold weighting and belief propagation.',100,240,470,150,25,navy,true);
 box(s,'Evidence',720,190,250,34,24,blue,true); bullets(s,['Both training K10 values recovered exactly','Blind K0 recovered by schedule inversion','All 1,048,576 ciphertext pairs verified'],720,245,400,20,48); box(s,'Questions',100,560,250,34,24,blue,true); footer(s,10);}

for (const [i,slide] of p.slides.items.entries()) {
  const png=await p.export({slide,format:'png',scale:1});
  await fs.writeFile(`${outDir}/slide-${String(i+1).padStart(2,'0')}.png`,new Uint8Array(await png.arrayBuffer()));
}
const pptx=await PresentationFile.exportPptx(p); await pptx.save(outPptx); console.log(outPptx);
