#!/usr/bin/env node
// P05 packaging only. Does not load model/data or change production sources.
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';

const here = path.dirname(fileURLToPath(import.meta.url));
const tv3 = path.resolve(here, '../..');
const workspaceDir = path.join(tv3, 'deliverables/p05');
const buildDir = path.join(workspaceDir, '_build/slides');
const qaDir = process.env.P05_QA_DIR || path.join(workspaceDir, '_qa', `slides-${Date.now()}`);
const assetDir = path.join(workspaceDir, 'assets');
const runtimeRoot = '/home/khoi/.cache/codex-runtimes/codex-primary-runtime/dependencies';
const runtimeModules = process.env.RUNTIME_NODE_MODULES || path.join(runtimeRoot, 'node/node_modules');
const runtimePython = process.env.RUNTIME_PYTHON || path.join(runtimeRoot, 'python/bin/python');
const skillDir = process.env.P05_PRESENTATIONS_SKILL || '/home/khoi/.codex/plugins/cache/openai-primary-runtime/presentations/26.1112.11217/skills/presentations';
process.env.RUNTIME_NODE_MODULES = runtimeModules;
process.env.RUNTIME_NODE = path.join(runtimeRoot, 'node/bin/node');
process.env.RUNTIME_BIN_DIR = path.join(runtimeRoot, 'bin/override');
const requireRuntime = createRequire(path.join(runtimeModules, '__runtime__.cjs'));
const { Presentation, PresentationFile, FileBlob } = await import(pathToFileURL(requireRuntime.resolve('@oai/artifact-tool')).href);
const sharp = requireRuntime('sharp');
const C = { bg:'#FAFCFD', navy:'#15384D', teal:'#007E87', text:'#253E4D', muted:'#4F6571', line:'#7F969F', pale:'#EAF4F4', white:'#FFFFFF' };
const font = 'Noto Sans';
await Promise.all([assetDir, buildDir, qaDir].map(d => fs.mkdir(d, {recursive:true})));

const ca = {
  width:1152, height:400,
  nodes:[
    ['x','X',0,160,72,90],
    ['poolw','Mean theo W\nC × H × 1',108,65,170,90],
    ['poolh','Mean theo H\nC × 1 × W',108,270,170,90],
    ['cat','Concat',314,160,116,90],
    ['shared','Conv 1×1\nBN\nHardswish\nm = 16',466,135,170,140],
    ['split','Split',672,160,86,90],
    ['gh','Conv 1×1\nSigmoid aʰ',794,65,174,90],
    ['gw','Conv 1×1\nSigmoid aʷ',794,270,174,90],
    ['y','X × aʰ\n× aʷ\n= Y',1028,150,104,110],
  ],
  edges:[['x','poolw','right','left'],['x','poolh','right','left'],['poolw','cat','right','left'],['poolh','cat','right','left'],['cat','shared','right','left'],['shared','split','right','left'],['split','gh','right','left'],['split','gw','right','left'],['gh','y','right','left'],['gw','y','right','left']],
  lines:[[[36,160],[36,15],[1080,15],[1080,150]]],
};
const pipeline = {
  width:1152, height:420,
  nodes:[
    ['raw','Raw BGR\nuint8',0,0,140,76],
    ['lab','BGR / LAB',176,0,130,76],
    ['cl','CLAHE NumPy\ntrên L',342,0,188,76],
    ['bgr','BGR',566,0,90,76],
    ['lb','LetterBox\n640',692,0,190,76],
    ['rgb','RGB / CHW\nfloat01',918,0,214,76],
    ['yolo','YOLOv8-s\nbackbone / neck',0,240,240,76],
    ['p3','P3 / node15\n128 × 80 × 80',316,140,240,76],
    ['p4','P4 / node18\n256 × 40 × 40',316,240,240,76],
    ['p5','P5 / node21\n512 × 20 × 20',316,340,240,76],
    ['ca','CA22',628,140,150,76],
    ['pan','PAN node16\ngiữ nguyên',0,140,240,76],
    ['detect','Detect23',878,240,254,76],
    ['nms','NMS',878,340,100,76],
    ['xy','XYXY\nảnh gốc',1014,340,118,76],
  ],
  edges:[['raw','lab','right','left'],['lab','cl','right','left'],['cl','bgr','right','left'],['bgr','lb','right','left'],['lb','rgb','right','left'],['yolo','p3','right','left'],['yolo','p4','right','left'],['yolo','p5','right','left'],['p3','ca','right','left'],['ca','detect','right','top'],['p4','detect','right','left'],['p5','detect','right','left'],['detect','nms','bottom','top'],['nms','xy','right','left']],
  lines:[[[1025,76],[1025,100],[-20,100],[-20,278],[0,278]],[[436,140],[436,118],[120,118],[120,140]]],
};

function esc(t) { return t.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;'); }
function edgePoints(a,b,from='right',to='left') {
  const pt=(n,s) => ({left:[n[2],n[3]+n[5]/2],right:[n[2]+n[4],n[3]+n[5]/2],top:[n[2]+n[4]/2,n[3]],bottom:[n[2]+n[4]/2,n[3]+n[5]]}[s]);
  const p=pt(a,from), q=pt(b,to);
  if(p[0]===q[0]||p[1]===q[1]) return [p,q];
  if(from==='right' && to==='left') return [p,[(p[0]+q[0])/2,p[1]],[(p[0]+q[0])/2,q[1]],q];
  return [p,[q[0],p[1]],q];
}
function graphSvg(g,title,subtitle,footer) {
  const ox=64,oy=135,W=1280,H=g.height+240;
  const nodes=new Map(g.nodes.map(n=>[n[0],n]));
  const line=(pts,dashed=false)=>`<polyline points="${pts.map(([x,y])=>`${x+ox},${y+oy}`).join(' ')}" fill="none" stroke="${dashed?C.teal:C.line}" stroke-width="2" ${dashed?'stroke-dasharray="7 5"':''} marker-end="url(#arrow)"/>`;
  let svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10Z" fill="${C.line}"/></marker></defs><rect width="100%" height="100%" fill="white"/><g font-family="Noto Sans, sans-serif" fill="${C.navy}"><text x="64" y="51" font-size="35" font-weight="700">${esc(title)}</text><text x="64" y="94" font-size="23" fill="${C.muted}">${esc(subtitle)}</text>`;
  for(const [a,b,f,t] of g.edges) svg+=line(edgePoints(nodes.get(a),nodes.get(b),f,t));
  for(const [i,pts] of g.lines.entries()) svg+=line(pts,i===1);
  for(const [id,text,x,y,w,h] of g.nodes) {
    const emph=['cl','ca','shared','gh','gw','y'].includes(id);
    svg+=`<rect x="${x+ox}" y="${y+oy}" width="${w}" height="${h}" rx="5" fill="${emph?C.pale:C.white}" stroke="${emph?C.teal:C.line}" stroke-width="1.5"/>`;
    const ls=text.split('\n'); const cy=y+oy+h/2-(ls.length-1)*15;
    svg+=`<text x="${x+ox+w/2}" y="${cy}" text-anchor="middle" dominant-baseline="middle" font-size="23" font-weight="${emph?'600':'400'}">${ls.map((l,i)=>`<tspan x="${x+ox+w/2}" dy="${i?30:0}">${esc(l)}</tspan>`).join('')}</text>`;
  }
  svg+=`<text x="64" y="${H-34}" font-size="23" fill="${C.muted}">${esc(footer)}</text></g></svg>`;
  return svg;
}
for (const [stem,g,title,sub,foot] of [
  ['coordinate_attention',ca,'Coordinate Attention tại P3','Pool riêng hai trục, giữ tọa độ còn lại và tạo hai gate sigmoid','Y_c(i,j) = X_c(i,j) a_c^h(i) a_c^w(j). C = 128, r = 8, m = max(8,128//8) = 16.'],
  ['pipeline',pipeline,'Kiến trúc và pipeline P','CLAHE trước resize. CA chỉ nằm trên nhánh P3 trực tiếp vào Detect','Input 640. Bỏ batch dimension. Đường nét đứt là PAN node15–16 giữ nguyên.'],
]) {
  const svg=graphSvg(g,title,sub,foot);
  await fs.writeFile(path.join(assetDir,stem+'.svg'),svg);
  await sharp(Buffer.from(svg)).resize({width:2560}).png().toFile(path.join(assetDir,stem+'.png'));
}
console.log(JSON.stringify({assets: ['pipeline.svg','pipeline.png','coordinate_attention.svg','coordinate_attention.png'].map(x=>path.join(assetDir,x))}));
if(process.argv.includes('--assets-only')) process.exit(0);

const deck=Presentation.create({slideSize:{width:1280,height:720}});
function text(slide,name,str,x,y,w,h,size=28,color=C.text,bold=false,align='left') {
  const s=slide.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
  s.text=str;
  s.text.style={typeface:font,fontSize:size,color,bold,alignment:align,verticalAlignment:'top',wrap:'square',autoFit:'none',insets:0};
  return s;
}
function base(title,num,subtitle='') {
  const s=deck.slides.add();s.background.fill=C.bg;
  text(s,`title-${num}`,title,64,42,1152,66,44,C.navy,true);
  if(subtitle) text(s,`subtitle-${num}`,subtitle,64,116,1152,66,26,C.muted);
  text(s,`page-${num}`,String(num).padStart(2,'0'),1204,674,40,28,20,C.muted,false,'right');
  return s;
}
async function image(slide,name,id,stage,x,y,w,h) {
  const p=path.join(assetDir,`${id}_${stage}.png`);
  const bytes=await fs.readFile(p);
  return slide.images.add({blob:bytes,contentType:'image/png',alt:`${id}, ${stage}, Development preview 08/11/2026`,fit:'contain',position:{left:x,top:y,width:w,height:h}});
}
function nativeLine(slide,pts,{dashed=false,arrow=true,name='line'}={}) {
  for(let i=0;i<pts.length-1;i++){
    const [x1,y1]=pts[i], [x2,y2]=pts[i+1];
    slide.shapes.add({geometry:'connector',name:`${name}-${i}`,kind:'straight',position:{left:Math.min(x1,x2),top:Math.min(y1,y2),width:Math.abs(x2-x1),height:Math.abs(y2-y1),horizontalFlip:x2<x1,verticalFlip:y2<y1},line:{fill:dashed?C.teal:C.line,width:2,style:dashed?'dashed':'solid'},...(arrow&&i===pts.length-2?{tail:{type:'triangle',width:'sm',length:'sm'}}:{})});
  }
}
function nativeGraph(slide,g,ox,oy) {
  const nodes=new Map();
  for(const [id,str,x,y,w,h] of g.nodes) {
    const emph=['cl','ca','shared','gh','gw','y'].includes(id);
    const s=slide.shapes.add({geometry:'rect',name:`diagram-${id}`,position:{left:x+ox,top:y+oy,width:w,height:h},fill:emph?C.pale:C.white,line:{fill:emph?C.teal:C.line,width:1.5}});
    s.text=str;s.text.style={typeface:font,fontSize:23,color:C.navy,bold:emph,alignment:'center',verticalAlignment:'middle',insets:5,wrap:'square',autoFit:'none'};
    nodes.set(id,s);
  }
  // OOXML head is the source endpoint. Use tail so arrows follow data flow.
  for(const [a,b,from,to] of g.edges) slide.shapes.connect(nodes.get(a),nodes.get(b),{kind:'elbow',fromSide:from,toSide:to,line:{fill:C.line,width:2,style:'solid'},tail:{type:'arrow',width:'sm',length:'sm'}});
  for(const [i,pts] of g.lines.entries()) nativeLine(slide,pts.map(([x,y])=>[x+ox,y+oy]),{dashed:i===1,name:`bypass-${i}`});
}
const notesSources='Nguồn nội bộ: TV3/docs/proposed_method/P01_theory.md; TV3/src/proposed_method/; TV3/docs/proposed_method/P04_handoff.md; TV3/reports/proposed_method/technical_acceptance_20261108.md. Tài liệu tham khảo [1]–[5]: TV3/reports/proposed_method/references.md. Ảnh: TV3/deliverables/p05/assets/P03_metadata_20261108.json, tạo 08/11/2026, Development; không đọc Evaluation, không tính metric accuracy, không xuất prediction.';
function notes(slide,narration,specific='') {slide.speakerNotes.text=narration+'\n\n'+specific+'\n\n'+notesSources;}

// 1. Problem and method. Source image is never treated as a P failure case.
{
  const s=base('Bài toán và phương pháp P',1);
  text(s,'problem','Phát hiện bounding box\nD00 / D10 / D20',64,168,560,98,34,C.navy,true);
  text(s,'challenge','Tín hiệu nứt gần mức sáng nền.\nBiên yếu khó tách khỏi texture nhựa.',64,290,552,106,28);
  text(s,'method','CLAHE trên L\nCoordinate Attention tại P3\nYOLOv8-s',64,430,548,150,31,C.teal,true);
  text(s,'status','Production P đã khóa.\nE1 chưa cho thấy P dẫn đầu.',64,604,552,74,25,C.muted);
  await image(s,'problem-raw','Japan_000070','raw_bgr',714,150,466,466);
  text(s,'image-caption','Japan_000070, 600 × 600\nDevelopment inner-validation',714,630,480,60,23,C.muted);
  notes(s,'Bài toán là detection ba lớp, không phân đoạn. Bóng, texture, blur và độ mảnh có thể cùng gây khó, nên không quy mọi lỗi cho tương phản. CLAHE tác động lên mức sáng, CA tác động lên feature học được. P dùng scale s, baseline A/B dùng scale n nên so sánh khác model không tách được riêng ích lợi khối C. Ảnh chỉ minh họa đầu vào, không có prediction hay nhãn thất bại của P.','Nguồn: P01 mục 1–2; preprocessing.py; detector.py; metadata Japan_000070; [1], [4], [5].');
}
// 2. Global uint8 intensity display before and after CLAHE.
{
  const s=base('CLAHE trên kênh L',2,'Histogram cục bộ có clipping, CDF và nội suy LUT');
  text(s,'l-before-label','L trước CLAHE',64,184,350,36,25,C.navy,true);
  text(s,'l-after-label','L sau CLAHE',442,184,350,36,25,C.navy,true);
  await image(s,'l-before','Japan_000087','l_before',64,232,350,350);
  await image(s,'l-after','Japan_000087','l_after',442,232,350,350);
  text(s,'clahe-grid','8 × 8 ô, 256 mức L\nSố ô, không phải pixel.',842,208,374,98,27);
  text(s,'clahe-clip','clip_limit = 2.0\ncap = max(1, ⌊2N/256⌋)\nN là pixel mỗi ô.',842,336,374,130,25);
  text(s,'clahe-once','Đúng một lần trước resize.\nGiữ a,b khi ghép LAB.',842,504,374,98,27,C.teal,true);
  text(s,'clahe-caption','Japan_000087, Development train, 1024 × 1024. Cùng hiển thị uint8 toàn ảnh.',64,614,1152,35,23,C.muted);
  text(s,'clahe-limit','Giãn tương phản có thể làm rõ cả nứt và texture.',64,665,1120,34,25,C.muted);
  notes(s,'Code hiện tại tự tính histogram, cap, redistribution, LUT và bilinear interpolation bằng NumPy. Trong bước CLAHE, OpenCV chỉ đổi BGR/LAB. CLAHE không khử nhiễu và không bảo đảm tăng SNR. Run checkpoint 07/11 dùng CLAHE OpenCV; preview NumPy 08/11 dùng lại checkpoint đã train. Bằng chứng tương đương chỉ thuộc miền Development đã kiểm. Tắt CLAHE bằng boolean bypass, không dùng clip=0.','Nguồn: [2], [3]; clahe.py:18–90; preprocessing.py:54–76; metadata Japan_000087 và nguồn run.');
}
// 3. Native editable CA with an explicit identity path from X to multiplication.
{
  const s=base('Coordinate Attention tại P3',3,'Pool riêng hai trục, giữ tọa độ còn lại và tạo hai gate sigmoid');
  nativeGraph(s,ca,64,184);
  text(s,'ca-equation','Y_c(i,j) = X_c(i,j) a_c^h(i) a_c^w(j)',64,594,1152,46,31,C.teal,true,'center');
  text(s,'ca-bottleneck','P3 có C = 128. r = 8 tạo m = max(8, 128//8) = 16.',64,653,1120,40,25,C.muted);
  notes(s,'CA kế thừa Hou và cộng sự, không phải thuật toán mới của nhóm. Pool theo W giữ H và ngược lại. Hai gate sigmoid trong (0,1) đổi độ nổi tương đối, không bảo đảm khôi phục tín hiệu đã mất. Nhóm đặt một CA trên nhánh P3 cuối neck; chưa chứng minh vị trí này tối ưu. OFF trả đúng feature input và không chạy Conv/BN. Gate trung bình kênh để minh họa không phải segmentation mask hay bản giải thích nhân quả.','Nguồn: [1], [4]; attention.py; detector.py:27–45.');
}
// 4. Native graph matches the active detector's direct P3/CA/Detect branch.
{
  const s=base('Kiến trúc và pipeline P',4,'CLAHE trước resize. CA chỉ trên nhánh P3 trực tiếp vào Detect.');
  nativeGraph(s,pipeline,64,184);
  text(s,'pipeline-caption','Input 640. Bỏ batch dimension. Nét đứt: PAN node15–16 giữ nguyên.',64,646,1130,52,24,C.muted);
  notes(s,'Raw BGR uint8 qua BGR/LAB, CLAHE NumPy trên L, LAB về BGR, LetterBox 640, RGB/CHW/float01 rồi YOLOv8-s backbone/neck. P3/node15 sang CA22 sang Detect23; P4/node18 và P5/node21 vào Detect23. CA chỉ tác động đường P3 trực tiếp vào Detect, không chèn vào mọi nhánh PAN. Đường node15→16 giữ nguyên. NMS class-aware IoU 0.5, floor 0.001, tối đa 100 box; floor khác cutoff P0.30 đã khóa. API predict nhận raw BGR, trả boxes/class_ids/scores với 0/1/2=D00/D10/D20 và XYXY ảnh gốc. Bundle phải nạp bằng load_checkpoint của TV3, không dùng YOLO(best.pt) trực tiếp.','Nguồn: detector.py:27–45,103–125; preprocessing.py; TV2 p_handoff_contract.md; [5].');
}
// 5. Native tables use verified published E1/E3 values, not preview brightness.
function evidenceTable(slide, vals, x, y, widths, height, size=23) {
  const t=slide.tables.add({rows:vals.length,columns:vals[0].length,left:x,top:y,width:widths.reduce((a,b)=>a+b,0),height,columnWidths:widths,values:vals});
  t.borders.assign({style:'solid',fill:'#D9D9D9',width:1});
  for(let r=0;r<vals.length;r++){
    t.rows[r].height=height/vals.length;
    for(let c=0;c<vals[0].length;c++){
      const cell=t.getCell(r,c);
      cell.text.style={typeface:font,fontSize:size,color:r===0?C.white:C.text,bold:r===0,alignment:c===0?'left':'center',verticalAlignment:'middle',insets:9};
      cell.fill=r===0?C.navy:(r%2?C.white:'#F0F5F6');
    }
  }
}
{
  const s=base('Kết quả E1 và E3 trên Evaluation',5,'27 ảnh, 42 GT. AP trong [0,1]. P không dẫn đầu E1.');
  text(s,'e1-label','E1 các model A / B / C / P',64,182,460,36,26,C.navy,true);
  text(s,'e3-label','E3 cùng checkpoint, không train lại',604,182,612,36,26,C.navy,true);
  evidenceTable(s,[['Model','AP50'],['A','0.04293917'],['B','0.07837485'],['C','0.02147457'],['P','0.03265594']],64,232,[180,304],285,25);
  evidenceTable(s,[['Chế độ','AP50','F1 tại .30'],['full','0.03265594','0.083333'],['clahe_off','0.06911711','0'],['ca_off','0.00790084','0.037267'],['both_off','0.00869752','0']],604,232,[216,216,180],285,23);
  text(s,'e3-reading','CLAHE OFF có AP50 cao nhất E3.\nP/R/F1 tại cutoff 0.30 đều bằng 0.',604,548,612,82,27,C.teal,true);
  text(s,'e1-reading','P dùng scale s, A/B dùng scale n.\nChưa tách riêng tác động CLAHE/CA.',64,548,500,82,25,C.muted);
  text(s,'evidence-source','Nguồn: E1 CSV TV2 ngày09/11 và E3 manifest TV1. pycocotools 2.0.11.',64,654,1126,36,23,C.muted);
  notes(s,'E1 đã được An cho phép mở09/11. Hàng ALL có27Evaluation/42GT, cutoff A/B/C/P=.15/.05/.10/.30. P AP50 thấp hơn A/B, cao hơn C. E3 giữ cùng checkpoint SHA972fb4ac495248d79a49eed26bbbddea6b10cf88e566f60aecce7b93250a3f0e và cutoff0.30. Full P/R/F1=.333333/.047619/.083333, TP/FP/FN=2/4/40. CLAHEOFF P/R/F1=0/0/0, counts0/1/42. CAOFF3/116/39, bothOFF0/191/42. AP tích hợp thứ hạng scores, khác một điểm cutoff. Các run OFF có thể lệch phân bố vì train full ON. Không chọn lại production hoặc cutoff theo Evaluation.','Nguồn số: TV2/reports/tv2_e1_20261109/e1_results.csv; e1_replay_manifest.json; TV2/deliverables/E1_authorized_20261109/authorized_protocol.json; TV1/results/e3/evaluation/e3_run_manifest.json.');
}
// 6. Current technical readiness and production freeze remain distinct from acceptance.
{
  const s=base('Cấu hình khóa và giới hạn bàn giao',6);
  text(s,'locked-title','Production P',64,168,540,46,30,C.teal,true);
  text(s,'locked-config','clip2, grid8, r8, input640\nCLAHE ON, CA ON, cutoff0.30\nCheckpoint SHA256 972fb4ac…50a3f0e',64,232,570,144,27);
  text(s,'contribution-title','Đóng góp TV3',664,168,550,46,30,C.navy,true);
  text(s,'contribution-body','CLAHE NumPy trước resize.\nCA trên nhánh P3 và toggle có truy vết.\nKế thừa CLAHE, CA và YOLOv8.',664,232,550,144,26);
  text(s,'lock-order','Khóa sau E1, không chọn lại theo Evaluation.',64,418,1152,44,29,C.teal,true);
  text(s,'lock-date','Ngày khóa có hiệu lực: 13/11/2026 (leader xác nhận)',64,480,1152,40,26,C.muted);
  text(s,'limits','E2: sáu run Development inference-only, chưa có metric chất lượng.\nChưa có r4/r16 train nhất quán hoặc alpha điểm gãy E4.',64,544,1152,82,25);
  text(s,'ready','P05 sẵn bàn giao kỹ thuật. Nghiệm thu nhóm còn chờ xác nhận.',64,650,1126,40,27,C.teal,true);
  notes(s,'Leader KatoPan625 tạo Issue9 lúc2026-11-13T05:39:07Z=13/11 12:39:07+07. Leader xác nhận ngày khóa có hiệu lực 13/11/2026 tại https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184. Timestamp tạo issue chỉ là mốc công bố. Không lấy hạn15/11 làm ngày khóa. P_LOCK ghi toàn SHA. Không đổi checkpoint hoặc cutoff. E2 ngày14/11 có6JSON18inner-validation clip1/2/4 × CAON/OFF, không train lại, chưa tính metric vì fallbackTV4R1/R2. Chưa có weightsr4/r16. H3/E4 chưa xác nhận alpha. P01 thiếu bằng chứng trước-code. Candidate lịch sử vẫn chặn source drift, không phủ nhận production lock. P05 ownerKhôi due23/11, SheetChưa bắt đầu/Duyệtfalse, P01/P02/P03Duyệtfalse theo lượt rà soát hiện hành. Windows315passed0failed0skipped0warnings ởcommit63a382d8032e40a712004cad1807a012f4a72cc2/run43591100828 không kiểm P05 mới.','Nguồn: https://github.com/KatoPan625/Computer_Vision_41/issues/11#issuecomment-6879378184; TV3/docs/proposed_method/P_LOCK.md; P04_handoff.md; TV3/deliverables/e2_development_20261114/; Sheet do lượt rà soát hiện hành đọc.');
}

const draft=path.join(buildDir,'draft.pptx');
await (await PresentationFile.exportPptx(deck)).save(draft);
for(let i=0;i<deck.slides.items.length;i++){
  const slide=deck.slides.items[i];
  const blob=await deck.export({slide,format:'png',scale:1});
  await fs.writeFile(path.join(qaDir,`draft-slide-${i+1}.png`),new Uint8Array(await blob.arrayBuffer()));
  const layout=await slide.export({format:'layout'});
  await fs.writeFile(path.join(qaDir,`draft-slide-${i+1}.layout.json`),await layout.text());
}
const {finalizePresentation}=await import(pathToFileURL(path.join(skillDir,'container_tools/artifact_tool_utils.mjs')).href);
const publishPath=process.env.P05_FINAL_PATH || path.join(workspaceDir,'TV3_P05_slides.pptx');
// Finalizer output must be isolated from private QA receipts. Publish an exact
// byte copy only after validation; no LibreOffice mutation is involved.
const finalPath=path.join(buildDir,`validated-${Date.now()}`,'TV3_P05_slides.pptx');
await fs.mkdir(path.dirname(finalPath),{recursive:true});
const result=await finalizePresentation({
  workspaceDir,candidatePath:draft,finalPath,pythonExecutable:runtimePython,
  integrityValidatorPath:path.join(skillDir,'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(skillDir,'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit','--require-native-table-slide','5'],
  explicitTotalSlideCount:6,requiredNativeTableOwnerSlides:[5],requiredNativeChartOwnerSlides:[],
  fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,
  receiptPath:path.join(qaDir,'validation.json'),
});
await fs.copyFile(finalPath,publishPath);
const imported=await PresentationFile.importPptx(await FileBlob.load(publishPath));
for(let i=0;i<imported.slides.items.length;i++){
  const blob=await imported.export({slide:imported.slides.items[i],format:'png',scale:1});
  await fs.writeFile(path.join(qaDir,`slide-${i+1}.png`),new Uint8Array(await blob.arrayBuffer()));
}
console.log(JSON.stringify({finalPath:publishPath,validatedPath:finalPath,slideCount:6,qaDir,result}));
