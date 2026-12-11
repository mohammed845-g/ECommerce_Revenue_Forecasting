import { FileBlob, PresentationFile } from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1209-1414-0_26.1209.1414.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const p = await PresentationFile.importPptx(await FileBlob.load('C:/Users/SPEED/Downloads/Untitled design (1).pptx'));
const s=p.slides.getItem(0);
console.log('slideSize',s.size,'frame',s.frame,'elements',s.shapes.items.length);
const sh=s.shapes.add({geometry:'textbox',name:'test-text',position:{left:200,top:160,width:900,height:100},fill:'none',line:{style:'solid',fill:'none',width:0}});
sh.text='E-Commerce Revenue Forecasting';
sh.text.style={fontSize:'32pt',bold:true,typeface:'Arial',color:'#FFFFFF',insets:0,autoFit:'shrinkText'};
const blob=await p.export({slide:s,format:'png',scale:1});
await (await import('node:fs/promises')).writeFile('.codex-deck-build/template-preview.png',new Uint8Array(await blob.arrayBuffer()));
