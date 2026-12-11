import { FileBlob, PresentationFile } from 'file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1209-1414-0_26.1209.1414.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const path = 'C:/Users/SPEED/Downloads/Untitled design (1).pptx';
const p = await PresentationFile.importPptx(await FileBlob.load(path));
console.log('slides', p.slides.items.length, p.slideSize);
const x=await p.inspect({select:'$.slides[*]',include:['id','index','layout','elements.id','elements.name','elements.kind','elements.text']});
console.log(JSON.stringify(x.records.slice(0,2),null,2));
const blob=await p.export({slide:0,format:'png',scale:1});
await blob.save('.codex-deck-build/template-preview.png');


