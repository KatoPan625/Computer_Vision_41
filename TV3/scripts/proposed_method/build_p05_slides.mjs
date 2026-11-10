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
const qaDir = path.join(workspaceDir, '_qa/slides');
const assetDir = path.join(workspaceDir, 'assets');
const runtimeRoot = '/home/khoi/.cache/codex-runtimes/codex-primary-runtime/dependencies';
const runtimeModules = process.env.RUNTIME_NODE_MODULES || path.join(runtimeRoot, 'node/node_modules');
const runtimePython = process.env.RUNTIME_PYTHON || path.join(runtimeRoot, 'python/bin/python');
const skillDir = '/home/khoi/.codex/plugins/cache/openai-primary-runtime/presentations/26.1105.12137/skills/presentations';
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
const notesSources='Nguồn nội bộ: TV3/docs/proposed_method/P01_theory.md; TV3/src/proposed_method/; TV3/docs/proposed_method/P04_handoff.md; TV3/reports/proposed_method/technical_acceptance_20261108.md. Tài liệu tham khảo [1]–[5]: TV3/reports/proposed_method/references.md. Ảnh: TV3/.cache/acceptance_fc1p4xis/development_check/p03_preview/metadata.json, tạo 08/11/2026, Development; không đọc Evaluation, không tính metric accuracy, không xuất prediction.';
function notes(slide,narration,specific='') {slide.speakerNotes.text=narration+'\n\n'+specific+'\n\n'+notesSources;}

// 1. Problem and method. Source image is never treated as a P failure case.
{
  const s=base('Bài toán và phương pháp P',1);
  text(s,'problem','Phát hiện bounding box\nD00 / D10 / D20',64,168,560,98,34,C.navy,true);
  text(s,'challenge','Tín hiệu nứt gần mức sáng nền.\nBiên yếu khó tách khỏi texture nhựa.',64,290,552,106,28);
  text(s,'method','CLAHE trên L\nCoordinate Attention tại P3\nYOLOv8-s',64,430,548,150,31,C.teal,true);
  text(s,'status','Giả thuyết biểu diễn tốt hơn.\nHiệu quả còn chờ kiểm chứng.',64,604,552,74,25,C.muted);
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
  notes(s,'Raw BGR uint8 qua BGR/LAB, CLAHE NumPy trên L, LAB về BGR, LetterBox 640, RGB/CHW/float01 rồi YOLOv8-s backbone/neck. P3/node15 sang CA22 sang Detect23; P4/node18 và P5/node21 vào Detect23. CA chỉ tác động đường P3 trực tiếp vào Detect, không chèn vào mọi nhánh PAN. Đường node15→16 giữ nguyên. NMS class-aware IoU 0.5, floor 0.001, tối đa 100 box; floor không phải cutoff P đã chọn. API predict nhận raw BGR, trả boxes/class_ids/scores với 0/1/2=D00/D10/D20 và XYXY ảnh gốc. Bundle phải nạp bằng load_checkpoint của TV3, không dùng YOLO(best.pt) trực tiếp.','Nguồn: detector.py:27–45,103–125; preprocessing.py; TV2 p_handoff_contract.md; [5].');
}
// 5. Native ablation matrix plus two pairs of existing intermediate images.
{
  const s=base('Ảnh trung gian và đối chứng E3',5,'Japan_000345, Development inner-validation, 600 × 600. Ảnh full ON.');
  for(const [str,x,y] of [['BGR gốc',64,177],['BGR sau CLAHE',330,177],['P3 trước CA',64,437],['P3 sau CA',330,437]]) text(s,'preview-label-'+str,str,x,y,250,34,24,C.navy,true);
  await image(s,'ablation-raw','Japan_000345','raw_bgr',64,214,224,224);
  await image(s,'ablation-output','Japan_000345','output_bgr',330,214,224,224);
  await image(s,'ablation-p3-before','Japan_000345','p3_before_ca',64,474,224,224);
  await image(s,'ablation-p3-after','Japan_000345','p3_after_ca',330,474,224,224);
  const vals=[['Chế độ','CLAHE','CA'],['P11 full','ON','ON'],['P10 ca_off','ON','OFF'],['P01 clahe_off','OFF','ON'],['P00 both_off','OFF','OFF']];
  const t=s.tables.add({rows:5,columns:3,left:628,top:190,width:588,height:290,columnWidths:[330,138,120],values:vals});
  t.borders.assign({style:'solid',fill:'#D9E1E5',width:1});
  for(let r=0;r<5;r++){
    t.rows[r].height=58;
    for(let c=0;c<3;c++){
      const cell=t.getCell(r,c);cell.text.style={typeface:font,fontSize:24,color:r===0?C.white:C.text,bold:r===0,alignment:c===0?'left':'center',verticalAlignment:'middle',insets:10};
      cell.fill=r===0?C.navy:(r%2?C.white:'#F0F5F6');
    }
  }
  text(s,'ablation-common','Cùng checkpoint, không train lại.\nE3 chính thức còn chờ xác nhận.',628,514,588,84,28,C.teal,true);
  text(s,'feature-scale','Feature: mean(|feature|, kênh).\nCùng thang tuyến tính trước/sau.\nKhông suy accuracy từ độ sáng.',628,621,576,79,23,C.muted);
  notes(s,'Hai cặp raw/BGR sau CLAHE và P3 trước/sau CA là ảnh full ON của Japan_000345. Feature là mean(abs(feature), channel), cùng thang tuyến tính min 0, max 0.6510775089263916 cho ID này. Không có GT/prediction overlay hoặc accuracy. P01 trong bảng là mã toggle, khác mã nhiệm vụ P01. Bốn chế độ giữ cùng checkpoint và điều kiện suy luận. Bảng mô tả hỗ trợ kỹ thuật, E3 chính thức chưa chạy/xác nhận. Không gán ảnh full ON cho các biến thể chưa xuất. Runtime ablation không train lại, có thể lệch phân bố vì checkpoint train ON. Không đổi P00 thành YOLOv8-n.','Nguồn: metadata 08/11 Japan_000345; inspection.py; set_ablation trong detector.py; P04_handoff.');
}
// 6. Implementation contribution is distinct from pending detection evidence.
{
  const s=base('Đóng góp và giới hạn hiện tại',6);
  text(s,'done-heading','Đóng góp triển khai',64,168,550,46,30,C.teal,true);
  text(s,'done-body','CLAHE NumPy trước resize.\nCA tại P3, toggle có truy vết.\nTích hợp nhất quán trong pipeline.',64,230,550,150,28);
  text(s,'hypothesis-heading','Giả thuyết cần kiểm',664,168,550,46,30,C.navy,true);
  text(s,'hypothesis-body','Texture có thể gây FP.\nLượng tử hóa hoặc resize mất tín hiệu.\nCA có thể chú ý nhầm cấu trúc dài.\nChưa xác nhận alpha điểm gãy.',664,230,550,194,26);
  text(s,'pending-heading','Còn chờ xác nhận',64,440,1152,46,30,C.navy,true);
  text(s,'pending-body','M04 chọn cấu hình và cutoff/evaluator. An tiếp nhận B04.\nKhóa source/provenance P04 và protocol E3/E4.',64,504,1152,92,27);
  text(s,'conclusion','Có phần phương pháp và minh họa Development để bàn giao.\nHiệu quả detection và phiên bản cuối còn chờ xác nhận.',64,624,1130,72,29,C.teal,true);
  notes(s,'Không nhận CLAHE, CA hoặc YOLO là phát minh của nhóm. Run đã fine-tune là bằng chứng lifecycle, không là E2 hoàn tất. P01 chưa có chứng cứ Git đủ chứng minh dự đoán lưu trước khi code. Alpha điểm gãy chưa được xác nhận. Cấu hình, cutoff/evaluator, tiếp nhận B04, khóa source/provenance P04 và protocol E3/E4 còn chờ.','Nguồn: biên bản kỹ thuật 08/11 mục 2,4,7; P04_handoff; Sheet live 09/11 Công việc!A9:K29; [1]–[5].');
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
