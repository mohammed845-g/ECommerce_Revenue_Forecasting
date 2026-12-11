import fs from "node:fs/promises";
import path from "node:path";
import { FileBlob, PresentationFile } from "file:///C:/Program%20Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1209-1414-0_26.1209.1414.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";
import { pathToFileURL } from "node:url";
const ROOT = "C:/Users/SPEED/PycharmProjects/E-Commerce Revenue Forecasting & Annual Budget Planning";
const TEMPLATE = "C:/Users/SPEED/Downloads/Untitled design (1).pptx";
const OUTDIR = path.join(ROOT,"outputs","presentations"), BUILD = path.join(ROOT,".codex-deck-build");
const FINAL = path.join(OUTDIR,"Ecommerce_Revenue_Forecasting_Annual_Budget_Planning_updated.pptx");
const CANDIDATE = path.join(BUILD,"candidate.pptx");
const SKILL_DIR = "C:/Users/SPEED/.codex/plugins/cache/openai-primary-runtime/presentations/26.1209.12334/skills/Presentations";
const HELPER = path.join(SKILL_DIR,"container_tools","artifact_tool_utils.mjs");
const C={white:"#F5F7FB",muted:"#B9C7D8",dim:"#8798B2",cyan:"#26D7F2",blue:"#4485FF",pink:"#F35BD8",amber:"#FFD166",mint:"#9AF2D1",red:"#FF8295",panel:"#07111F/94",panel2:"#0B1830/94",line:"#29405E",dark:"#02040B/78"};
const FONT="Calibri";
function parseCsv(t){const rows=[];let row=[],field="",q=false;for(let i=0;i<t.length;i++){const c=t[i];if(q){if(c==='"'&&t[i+1]==='"'){field+='"';i++;}else if(c==='"')q=false;else field+=c;}else if(c==='"')q=true;else if(c===","){row.push(field);field="";}else if(c==="\n"){row.push(field.replace(/\r$/,""));rows.push(row);row=[];field="";}else field+=c;}if(field.length||row.length){row.push(field.replace(/\r$/,""));rows.push(row);}const h=rows.shift()||[];return rows.filter(r=>r.some(v=>v!=="")).map(r=>Object.fromEntries(h.map((k,i)=>[k,r[i]??""])));}
async function readRows(rel){return parseCsv(await fs.readFile(path.join(ROOT,rel),"utf8"));}
const num=v=>Number(v), moneyM=(v,d=2)=>"$"+(v/1e6).toFixed(d)+"M", moneyK=v=>"$"+Math.round(v/1000).toLocaleString("en-US")+"K", pct=(v,d=1)=>Number(v).toFixed(d)+"%";
function rect(s,n,x,y,w,h,fill,o={}){return s.shapes.add({geometry:o.geometry||"rect",name:n,position:{left:x,top:y,width:w,height:h},fill:fill||"none",line:o.line||{style:"solid",fill:"none",width:0}});}
function text(s,n,v,x,y,w,h,sz=18,col=C.white,o={}){const sh=s.shapes.add({geometry:"textbox",name:n,position:{left:x,top:y,width:w,height:h},fill:"none",line:{style:"solid",fill:"none",width:0}});sh.text=String(v);sh.text.style={typeface:FONT,fontSize:sz+"pt",color:col,bold:!!o.bold,italic:!!o.italic,alignment:o.align||"left",verticalAlignment:o.valign||"top",autoFit:"shrinkText",wrap:"square",insets:0};return sh;}
function rule(s,n,x,y,w,h=2,col=C.line){return rect(s,n,x,y,w,h,col);}
function panel(s,n,x,y,w,h,fill=C.panel){return rect(s,n,x,y,w,h,fill,{geometry:"roundRect",line:{style:"solid",fill:"#3D5876/70",width:1}});}
function header(s,title,subtitle,page,kicker="PROJECT FINDINGS"){rect(s,"header-accent-"+page,112,61,7,45,C.cyan);text(s,"section-"+page,kicker.toUpperCase(),140,60,450,26,12,C.cyan,{bold:true});text(s,"title-"+page,title,140,88,1640,66,30,C.white,{bold:true});text(s,"subtitle-"+page,subtitle,140,157,1640,32,16,C.muted);rule(s,"header-rule-"+page,140,202,1640,2,"#3A5069/85");}
function footer(s,page,source,label="E-COMMERCE REVENUE | ANNUAL PLANNING"){rule(s,"footer-rule-"+page,140,988,1640,1,"#41536B/70");text(s,"source-"+page,"Source: "+source,140,999,1440,22,10,C.muted);text(s,"footer-label-"+page,label,140,1032,1250,22,10,C.dim,{bold:true});text(s,"page-"+page,String(page).padStart(2,"0")+" / 16",1650,1030,130,24,10,C.muted,{align:"right"});}
function notes(s,cues,sources){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});}
function metric(s,n,x,y,w,label,value,detail,accent=C.cyan){panel(s,"metric-panel-"+n,x,y,w,148,C.panel);rect(s,"metric-accent-"+n,x,y,6,148,accent);text(s,"metric-label-"+n,label.toUpperCase(),x+24,y+18,w-45,24,12,C.muted,{bold:true});text(s,"metric-value-"+n,value,x+24,y+48,w-45,54,32,C.white,{bold:true});text(s,"metric-detail-"+n,detail,x+24,y+108,w-45,25,13,accent);}
function drawVerticalBars(s,n,d,x,y,w,h,max,o={}){const bottom=y+h-56,top=y+30,chartH=bottom-top,count=d.length,step=(w-70)/count,bw=Math.min(o.barWidth||step*.56,step-8);rule(s,n+"-baseline",x+36,bottom,w-55,2,"#6E829E");d.forEach((a,i)=>{const bh=Math.max(3,a.value/max*chartH),bx=x+43+i*step+(step-bw)/2,by=bottom-bh;rect(s,n+"-bar-"+i,bx,by,bw,bh,a.color||o.color||C.blue);if(o.labels!==false)text(s,n+"-value-"+i,a.label||moneyK(a.value),bx-22,Math.max(y,by-29),bw+44,24,11,o.labelColor||C.white,{bold:true,align:"center"});text(s,n+"-category-"+i,a.category,bx-24,bottom+10,bw+48,34,11,C.muted,{align:"center"});});}
function drawHorizontalBars(s,n,d,x,y,w,rowH,max,o={}){d.forEach((a,i)=>{const yy=y+i*rowH;text(s,n+"-label-"+i,a.category,x,yy,w*.37,rowH-4,o.fontSize||13,C.white,{bold:!!o.boldLabels,valign:"middle"});const bx=x+w*.37,bw=w*.44,bh=Math.min(26,rowH*.46);rect(s,n+"-track-"+i,bx,yy+(rowH-bh)/2,bw,bh,"#17283F");rect(s,n+"-bar-"+i,bx,yy+(rowH-bh)/2,Math.max(3,bw*a.value/max),bh,a.color||o.color||C.cyan);text(s,n+"-value-"+i,a.label||moneyK(a.value),bx+bw+13,yy,w*.19-13,rowH-4,o.valueSize||12,C.white,{bold:true,valign:"middle"});});}
function panelTitle(s,n,title,x,y,w){text(s,n,title,x,y,w,30,16,C.white,{bold:true});rule(s,n+"-rule",x,y+37,w,2,C.cyan);}
function setupBody(page,title,subtitle,kicker){const s=slides[page-1];header(s,title,subtitle,page,kicker);return s;}
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(pathToFileURL(HELPER).href);
const yearly=(await readRows("outputs/financial/yearly_financials.csv")).filter(r=>Number(r.y)>=2020&&Number(r.y)<=2023);
const monthly=(await readRows("outputs/financial/monthly_financials_reference.csv")).filter(r=>r.month.startsWith("2023-"));
const categories=await readRows("outputs/financial/category_performance.csv"), departments=await readRows("outputs/financial/department_performance.csv");
const scenarios=await readRows("outputs/budget/annual_budget_scenarios.csv"), qback=await readRows("outputs/budget/backtest_quarterly.csv");
const annualBack=(await readRows("outputs/budget/backtest_annual.csv"))[0], forecast=await readRows("outputs/forecasts/forecast_next12.csv");
await fs.mkdir(BUILD,{recursive:true});await fs.mkdir(OUTDIR,{recursive:true});
const presentation=await PresentationFile.importPptx(await FileBlob.load(TEMPLATE));
if(presentation.slides.items.length!==16)throw new Error("Template slide count changed");
const slides=Array.from({length:16},(_,i)=>presentation.slides.getItem(i));

// 1 Cover
{
const s=slides[0];rect(s,"cover-left-shade",0,0,1050,1080,C.dark);rect(s,"cover-accent-cyan",142,197,190,7,C.cyan);rect(s,"cover-accent-pink",336,197,74,7,C.pink);
text(s,"cover-kicker","DATA TO DECISIONS",142,228,600,30,14,C.cyan,{bold:true});
text(s,"cover-title","E-Commerce Revenue\nForecasting &\nAnnual Budget Planning",142,292,910,265,41,C.white,{bold:true});
text(s,"cover-subtitle","A project review from historical performance to scenario-based planning",145,592,830,72,20,C.muted);
text(s,"cover-scope","59 complete months  |  Feb 2019–Dec 2023",145,714,820,34,15,C.white,{bold:true});
text(s,"cover-horizon","Modelled forecast horizon  |  Jan–Dec 2024 (retrospective project output)",145,755,830,48,14,C.muted);
text(s,"cover-date","December 11, 2026",145,880,500,32,15,C.muted,{italic:true});
text(s,"cover-caption","Historical results  |  Forecast method  |  Budget scenarios  |  Power BI report",145,964,840,30,13,C.dim);
notes(s,["Introduce the project as an end-to-end revenue planning workflow. The modelled outlook ends in December 2024 and is presented as a retrospective project output."],["Project reports generated 2026-12-11; supplied Power BI report; project data exports."]);
}
// 2 Executive readout
{
const s=setupBody(2,"2023 closed at $2.96M net revenue and 51.9% gross margin","Revenue doubled year over year while gross margin stayed close to 52%","EXECUTIVE READOUT");
metric(s,"2023-revenue",140,235,470,"2023 Net Revenue","$2.96M","+103% year over year",C.cyan);
metric(s,"2023-profit",640,235,470,"2023 Gross Profit","$1.54M","51.9% gross margin",C.pink);
metric(s,"model-window",1140,235,630,"Analysis window","59 months","Feb 2019–Dec 2023; complete months",C.amber);
panel(s,"exec-chart-panel",140,414,1030,520);panelTitle(s,"exec-chart-title","Net Revenue by full year",176,438,945);
drawVerticalBars(s,"exec-revenue-chart",yearly.map(r=>({category:r.y,value:num(r.net_revenue),label:moneyM(num(r.net_revenue),2),color:C.blue})),178,486,920,395,3.2e6,{barWidth:115});
panel(s,"exec-insight-panel",1200,414,570,520,C.panel2);panelTitle(s,"exec-insight-title","What the result says",1235,438,500);
text(s,"exec-insight-main","Scale expanded faster than basket value",1235,495,495,80,24,C.white,{bold:true});
text(s,"exec-insight-body","New customer volume led growth. The average order value stayed near $72, so retention and repeat purchasing are the main commercial opportunity.",1235,598,495,145,17,C.muted);
text(s,"exec-insight-margin","Monthly gross margin stayed within 50.6%–53.6%",1235,792,495,54,16,C.cyan,{bold:true});
footer(s,2,"Financial Analysis Report; yearly_financials.csv; KPI export");
notes(s,["Lead with the 2023 result and stable margin. The series is synthetic, so the growth is a feature of this dataset and should not be treated as a market forecast."],["outputs/financial/Financial_Analysis_Report.md","outputs/financial/yearly_financials.csv","outputs/financial/kpis.csv"]);
}
// 3 Project stages and code map
{
const s=setupBody(3,"A staged Python workflow turns transaction files into a budget","Each script produces a documented output used by the next phase","PROJECT STAGES & CODE");
const stages=[
 {x:140,w:390,n:"01  Prepare the data",files:"final_cleaning.py  ·  validate_data.py",body:"Join source tables, enforce keys and chronology, and record rejected rows.\n100,000 users · 125,226 orders · 29,120 products"},
 {x:550,w:390,n:"02  Explore & define finance",files:"01_Exploratory_Data_Analysis.py\n02_Financial_Analysis.py",body:"Check completeness and patterns, then calculate policy-based Net Revenue, COGS and Gross Profit."},
 {x:960,w:390,n:"03  Build & evaluate forecasts",files:"03_Feature_Engineering.py\n04_Revenue_Forecasting.py · 05_Model_Evaluation.py\n05b_Final_Forecast.py",body:"Create lagged features, compare baselines and candidate models using expanding-window validation, then produce the final forecast."},
 {x:1370,w:400,n:"04  Plan & present",files:"06_Budget_Planning.py\n07_Prepare_PowerBI_SQLServer.py",body:"Turn the forecast into scenarios, backtest against 2023, and prepare curated facts, dimensions and SQL/Power BI tables."}
];
for(const [i,d] of stages.entries()){panel(s,"code-stage-"+i,d.x,246,d.w,365,C.panel2);text(s,"code-stage-num-"+i,d.n,d.x+20,270,d.w-40,36,17,i===3?C.pink:C.cyan,{bold:true});rule(s,"code-stage-rule-"+i,d.x+20,314,d.w-40,2,C.line);text(s,"code-stage-files-"+i,d.files,d.x+20,333,d.w-40,82,12,C.amber,{bold:true});text(s,"code-stage-body-"+i,d.body,d.x+20,425,d.w-40,160,14,C.muted);}
panel(s,"code-snippet-panel",140,636,1630,298,C.panel);text(s,"code-snippet-heading","The core calculations, in plain Python",176,660,660,30,15,C.cyan,{bold:true});
text(s,"code-snippet","net_revenue = gross_sales - cancelled_sales - returned_sales\nforecast = get_forecaster(selected_model)(train, future_days, 12)\nscenario_cogs = scenario_revenue * historical_cost_ratio_quantile",176,703,1030,142,16,C.white,{bold:true});
text(s,"code-snippet-explain","The first line applies the documented revenue policy. The second calls the selected forecasting model for twelve months. Budget code then applies scenario-specific cost ratios to convert revenue into COGS and Gross Profit.",1230,699,495,175,14,C.muted);
footer(s,3,"src/*.py; docs/roadmap_status.md; outputs/forecasts; outputs/budget");
notes(s,["Walk through the repository as a reproducible pipeline: cleaning and validation, EDA and financial policy, feature engineering and model evaluation, then budget scenarios and Power BI packaging.","The code snippet illustrates the logic rather than serving as a complete runnable program. Forecast evaluation separates expanding-window CV from the final holdout; budget backtesting uses only data available before 2023.","Dataset is synthetic, and the Jan–Dec 2024 forecast is a retrospective project output."],["src/final_cleaning.py","src/validate_data.py","src/01_Exploratory_Data_Analysis.py","src/02_Financial_Analysis.py","src/03_Feature_Engineering.py","src/04_Revenue_Forecasting.py","src/05_Model_Evaluation.py","src/05b_Final_Forecast.py","src/06_Budget_Planning.py","src/07_Prepare_PowerBI_SQLServer.py","docs/roadmap_status.md"]);
}
// 4 Revenue policy and reconciliation
{
const s=setupBody(4,"A documented revenue policy keeps the model’s target consistent","Net Revenue deducts cancelled and returned items on their original order cohort","REVENUE POLICY");
panel(s,"recon-panel",140,244,1050,690);panelTitle(s,"recon-title","Reconciliation into the 59-month modelling window",176,270,980);
const rows=[["Gross Sales — all rows","$8.731M",C.white,"total"],["Rows without created_at","−$0.268M",C.red,"deduct"],["Gross Sales — dated","$8.463M",C.cyan,"subtotal"],["Cancelled Sales","−$1.563M",C.red,"deduct"],["Returned Sales","−$0.741M",C.red,"deduct"],["Net Revenue — dated","$6.159M",C.cyan,"subtotal"],["Partial months outside window","−$0.317M",C.red,"deduct"],["Net Revenue — model window","$5.842M",C.mint,"total"],["Matching COGS","−$2.812M",C.amber,"deduct"],["Gross Profit — model window","$3.030M",C.pink,"total"]];
rows.forEach((r,i)=>{const yy=327+i*55;if(r[3]==="total")rect(s,"recon-row-fill-"+i,166,yy-4,994,48,"#0D1D32/82");text(s,"recon-label-"+i,r[0],184,yy,655,34,14,r[3]==="total"?C.white:C.muted,{bold:r[3]==="total"});text(s,"recon-value-"+i,r[1],868,yy,260,34,15,r[2],{bold:true,align:"right"});if(i<rows.length-1)rule(s,"recon-divider-"+i,184,yy+40,944,1,"#33445C/70");});
panel(s,"policy-panel",1220,244,550,690,C.panel2);panelTitle(s,"policy-title","Target definition",1255,270,480);
text(s,"policy-formula","Net Revenue = Gross Sales\n− Cancelled Sales\n− Returned Sales",1255,324,465,128,22,C.white,{bold:true});
text(s,"policy-cost","Gross Profit = Net Revenue − COGS",1255,474,465,45,17,C.cyan,{bold:true});rule(s,"policy-divider",1255,541,475,2,C.line);
text(s,"policy-choices","Created date assigns each item to its order month. Returns are deducted from that original cohort. Shipped and Processing items remain included under the project policy.",1255,571,465,150,16,C.muted);
text(s,"policy-caveat","Policy choices are documented assumptions for a synthetic dataset.",1255,775,465,76,15,C.amber,{bold:true});
footer(s,4,"Revenue Recognition Policy v1.0; Financial Analysis Report");
notes(s,["Walk through the reconciliation from all-row Gross Sales to the complete-month Net Revenue target. Returned and cancelled sales are deducted once; COGS follows the retained Net Revenue rows.","The policy document is marked draft and lists decisions that require business approval if this method is transferred to a real operating dataset."],["docs/revenue_policy.md","outputs/financial/Financial_Analysis_Report.md","outputs/financial/reconciliation.csv"]);
}
// 5 Historical trajectory
{
const s=setupBody(5,"Full-year Net Revenue grew 6.7× from 2020 to 2023","Growth was strong but uneven; annual changes did not decline every year","HISTORICAL PERFORMANCE");
panel(s,"history-panel",140,244,1110,690);panelTitle(s,"history-chart-title","Net Revenue by full year",176,270,1035);
drawVerticalBars(s,"history-bars",yearly.map(r=>({category:r.y,value:num(r.net_revenue),label:moneyM(num(r.net_revenue),2),color:r.y==="2023"?C.cyan:C.blue})),178,324,1015,520,3.15e6,{barWidth:145});
panel(s,"history-insight-panel",1280,244,490,690,C.panel2);panelTitle(s,"history-insight-title","Annual growth",1314,270,420);
const growth=yearly.slice(1).map(r=>({year:r.y,value:num(r["yoy_%"])}));
growth.forEach((g,i)=>{const yy=339+i*104;text(s,"history-year-"+i,g.year,1314,yy,150,32,15,C.muted,{bold:true});text(s,"history-yoy-"+i,"+"+pct(g.value),1470,yy-5,220,47,25,[C.cyan,C.pink,C.amber][i],{bold:true,align:"right"});if(i<growth.length-1)rule(s,"history-growth-rule-"+i,1314,yy+61,376,1,C.line);});
text(s,"history-margin-title","2023 gross margin",1314,694,390,28,13,C.muted,{bold:true});text(s,"history-margin-value","51.9%",1314,731,390,56,30,C.white,{bold:true});text(s,"history-margin-note","Monthly range 50.6%–53.6%",1314,803,390,34,14,C.cyan);
footer(s,5,"yearly_financials.csv; Financial Analysis Report");
notes(s,["The series grows quickly, but the year-over-year pattern is not monotonic: growth slowed in 2022 and accelerated again in 2023.","Gross margin stayed near 52%, making demand momentum a more visible source of forecast risk than the average cost ratio."],["outputs/financial/yearly_financials.csv","outputs/financial/Financial_Analysis_Report.md"]);
}
// 6 Category and department economics
{
const s=setupBody(6,"Outerwear and jeans lead revenue, but their margins differ","The largest category contributes about 12% of Net Revenue; mix and margin need separate views","CATEGORY & DEPARTMENT");
panel(s,"category-rank-panel",140,244,1040,690);panelTitle(s,"category-rank-title","Top five categories by Net Revenue",176,270,970);
const top5=[...categories].sort((a,b)=>num(b.net_revenue)-num(a.net_revenue)).slice(0,5);
drawHorizontalBars(s,"category-top5",top5.map(r=>({category:r.category,value:num(r.net_revenue),label:moneyK(num(r.net_revenue)),color:r.category==="Outerwear & Coats"?C.cyan:C.blue})),178,332,970,88,700000,{fontSize:13,valueSize:13});
panel(s,"category-insight-panel",1210,244,560,690,C.panel2);panelTitle(s,"category-insight-title","Where to look closer",1245,270,490);
const jeans=categories.find(r=>r.category==="Jeans"), outer=categories.find(r=>r.category==="Outerwear & Coats");
const lo=categories.reduce((a,b)=>num(a["margin_%"])<num(b["margin_%"])?a:b), hi=categories.reduce((a,b)=>num(a["margin_%"])>num(b["margin_%"])?a:b);
const men=departments.find(r=>r.department==="Men"), women=departments.find(r=>r.department==="Women");
text(s,"category-top-share","TOP FIVE",1245,325,200,24,12,C.cyan,{bold:true});text(s,"category-top-share-value","43.5% of Net Revenue",1245,357,445,40,20,C.white,{bold:true});
rule(s,"category-insight-rule-1",1245,414,455,1,C.line);
text(s,"category-jeans","Jeans",1245,440,175,24,14,C.muted,{bold:true});text(s,"category-jeans-margin",pct(num(jeans["margin_%"]))+" margin",1420,440,275,28,16,C.amber,{bold:true,align:"right"});
text(s,"category-outerwear","Outerwear & Coats",1245,480,245,24,14,C.muted,{bold:true});text(s,"category-outerwear-share",pct(num(outer["net_share_%"]))+" of revenue",1490,480,205,28,14,C.cyan,{bold:true,align:"right"});
rule(s,"category-insight-rule-2",1245,531,455,1,C.line);
text(s,"category-margin-range","Category gross margin",1245,553,420,24,14,C.muted,{bold:true});
text(s,"category-margin-extremes",pct(num(lo["margin_%"]))+" "+lo.category+"\n"+pct(num(hi["margin_%"]))+" "+hi.category,1245,589,470,74,15,C.white,{bold:true});
rule(s,"category-insight-rule-3",1245,682,455,1,C.line);
text(s,"category-department-label","DEPARTMENT MARGINS",1245,705,300,24,12,C.cyan,{bold:true});
text(s,"category-dept-values","Men  "+pct(num(men["margin_%"]))+"     Women  "+pct(num(women["margin_%"])),1245,741,470,36,16,C.white,{bold:true});
text(s,"category-caveat","Category and department tables are aggregate views, not monthly series.",1245,813,455,55,13,C.amber);
footer(s,6,"category_performance.csv; department_performance.csv; Financial Analysis Report");
notes(s,["Separate sales scale from unit economics. Outerwear & Coats is the largest category; Jeans also has high sales but a lower margin than the top categories.","The current category and department exports are aggregated, so they do not support monthly filters or time trends."],["outputs/financial/category_performance.csv","outputs/financial/department_performance.csv","outputs/financial/Financial_Analysis_Report.md"]);
}
// 7 Customer economics
{
const s=setupBody(7,"Customer volume drove growth more than basket size","New buyers contributed most revenue; repeat purchasing is the clearest retention opportunity","CUSTOMER ECONOMICS");
panel(s,"customer-mix-panel",140,244,1010,690);panelTitle(s,"customer-mix-title","Net Revenue mix by customer tenure",176,270,940);
text(s,"customer-first-label","First 12 months",180,342,340,30,16,C.white,{bold:true});text(s,"customer-last-label","Last 12 months",180,471,340,30,16,C.white,{bold:true});
const bx=510,bw=570,bh=58;rect(s,"customer-first-new",bx,338,bw*.96,bh,C.cyan);rect(s,"customer-first-repeat",bx+bw*.96,338,bw*.04,bh,C.pink);
text(s,"customer-first-new-label","New customers 96%",bx+18,355,bw*.65,28,16,"#03111C",{bold:true});
rect(s,"customer-last-new",bx,466,bw*.68,bh,C.cyan);rect(s,"customer-last-repeat",bx+bw*.68,466,bw*.32,bh,C.pink);
text(s,"customer-last-new-label","New 68%",bx+18,483,bw*.35,28,15,"#03111C",{bold:true});
text(s,"customer-last-repeat-label","Returning 32%",bx+bw*.68+10,483,bw*.32-20,28,13,C.white,{bold:true,align:"center"});
text(s,"customer-mix-explain","New-customer revenue share fell as the active customer base expanded, but remained the majority of the latest 12 months.",180,585,890,88,17,C.muted);
panel(s,"customer-kpi-panel",1190,244,580,690,C.panel2);panelTitle(s,"customer-kpi-title","Customer signals",1225,270,510);
const cust=[["Repeat customer rate","28.2%",C.cyan],["Orders per customer","1.37",C.pink],["Average order value","$72.07",C.amber],["Search share of Net Revenue","70.0%",C.mint]];
cust.forEach((c,i)=>{const yy=330+i*128;text(s,"customer-kpi-label-"+i,c[0],1225,yy,330,25,13,C.muted,{bold:true});text(s,"customer-kpi-value-"+i,c[1],1225,yy+34,465,50,28,c[2],{bold:true});if(i<cust.length-1)rule(s,"customer-kpi-rule-"+i,1225,yy+98,475,1,C.line);});
footer(s,7,"Financial Analysis Report; KPI export; customer and traffic-source analyses");
notes(s,["Revenue grew as active customers expanded; average basket value did not rise in step. That points to retention and repeat behaviour as useful planning levers.","Customer measures are aggregated project outputs; no personal customer records are included in the Power BI model."],["outputs/financial/Financial_Analysis_Report.md","outputs/financial/kpis.csv","outputs/financial/new_vs_returning_by_month.csv","outputs/financial/segment_traffic_source.csv"]);
}
// 8 Model selection and reliability
{
const s=setupBody(8,"Cross-validation favoured the ensemble, but the holdout warns against overconfidence","The selected model improved on its benchmark in CV; the final six-month check was materially harder","MODEL SELECTION & VALIDATION");
panel(s,"model-chart-panel",140,244,1050,690);panelTitle(s,"model-chart-title","MAPE comparison (lower is better)",176,270,980);
const bars=[{category:"Selected model · CV h1–12",value:9.16,label:"9.2%",color:C.cyan},{category:"Benchmark · CV h1–12",value:11.06,label:"11.1%",color:C.blue},{category:"Selected model · holdout",value:14.11,label:"14.1%",color:C.pink}];
bars.forEach((b,i)=>{const yy=352+i*145;text(s,"model-bar-label-"+i,b.category,178,yy,940,28,15,C.white,{bold:true});rect(s,"model-track-"+i,178,yy+42,790,38,"#17283F");rect(s,"model-bar-"+i,178,yy+42,790*b.value/16,38,b.color);text(s,"model-bar-value-"+i,b.label,986,yy+42,160,38,17,b.color,{bold:true,align:"right",valign:"middle"});});
panel(s,"model-guardrail-panel",1220,244,550,690,C.panel2);panelTitle(s,"model-guardrail-title","What the checks support",1255,270,480);
text(s,"model-selected","ens_drift_ridge_gb",1255,324,465,36,20,C.white,{bold:true});
text(s,"model-cv-gain","17% lower h1–12 CV MAPE vs benchmark\nWon 67% of folds",1255,373,465,76,16,C.cyan,{bold:true});
rule(s,"model-rule-1",1255,475,465,1,C.line);
text(s,"model-holdout","Holdout: Jul–Dec 2023\nOne origin, six months\nBias −15.8%",1255,498,465,93,16,C.white,{bold:true});
rule(s,"model-rule-2",1255,617,465,1,C.line);
text(s,"model-intervals","80% band covered 17% of holdout months\n90% band covered 33%",1255,642,465,72,15,C.amber,{bold:true});
text(s,"model-conclusion","Treat the holdout as a warning signal, not proof of model superiority.",1255,772,465,82,15,C.muted);
footer(s,8,"Model Comparison Report; Final Forecast Report; selected_model.json");
notes(s,["Cross-validation selected the ensemble by the documented acceptance rule. Its 1.9-point absolute MAPE gap versus the benchmark is about a 17% relative improvement.","The holdout has only one six-month origin and the intervals under-covered it; the result is a sanity check, not a statistical guarantee."],["outputs/forecasts/Model_Comparison_Report.md","outputs/forecasts/Final_Forecast_Report.md","outputs/forecasts/selected_model.json","outputs/forecasts/holdout_metrics.csv"]);
}
// 9 Forecast path
{
const s=setupBody(9,"The 2024 forecast assumed a sharp continuation of recent growth","Retrospective model output for Jan–Dec 2024; it is not a 2024 actual result","FORECAST OUTPUT");
panel(s,"forecast-chart-panel",140,244,1190,690);panelTitle(s,"forecast-chart-title","Monthly Net Revenue forecast with 80% interval",176,270,1120);
const chartX=180,chartY=330,chartW=1090,chartH=500,bottom=chartY+chartH-54,max=1e6,step=(chartW-70)/forecast.length,barW=32;
rule(s,"forecast-baseline",chartX+38,bottom,chartW-55,2,"#71829C");
forecast.forEach((r,i)=>{const val=num(r.forecast),lo=num(r.lower_80),hi=num(r.upper_80),cx=chartX+42+i*step+step/2,yV=bottom-val/max*(chartH-105),yL=bottom-lo/max*(chartH-105),yH=bottom-hi/max*(chartH-105);rect(s,"forecast-bar-"+i,cx-barW/2,yV,barW,bottom-yV,C.blue);rect(s,"forecast-range-"+i,cx-2,yH,4,yL-yH,C.cyan);rect(s,"forecast-cap-high-"+i,cx-10,yH-2,20,3,C.cyan);rect(s,"forecast-cap-low-"+i,cx-10,yL-1,20,3,C.cyan);text(s,"forecast-value-"+i,moneyK(val),cx-34,Math.max(chartY+5,yV-28),68,22,10,C.white,{bold:true,align:"center"});text(s,"forecast-month-"+i,r.month.slice(5),cx-28,bottom+9,56,22,10,C.muted,{align:"center"});});
panel(s,"forecast-total-panel",1360,244,410,690,C.panel2);panelTitle(s,"forecast-total-title","Annual outlook",1395,270,340);
text(s,"forecast-total-value","$7.45M",1395,330,335,58,34,C.white,{bold:true});text(s,"forecast-total-caption","Base Net Revenue forecast",1395,391,335,28,14,C.cyan);rule(s,"forecast-total-rule-1",1395,445,335,1,C.line);
text(s,"forecast-interval-title","Indicative annual 80% band",1395,470,335,25,13,C.muted,{bold:true});text(s,"forecast-interval-value","$6.15M–$8.13M",1395,506,335,38,19,C.white,{bold:true});rule(s,"forecast-total-rule-2",1395,567,335,1,C.line);
text(s,"forecast-growth-title","vs 2023 actual",1395,590,335,25,13,C.muted,{bold:true});text(s,"forecast-growth-value","+152%",1395,628,335,52,30,C.pink,{bold:true});
text(s,"forecast-runrate","Forecast is 73% above the annualised last-three-month run rate ($4.30M).",1395,704,335,80,14,C.amber);
text(s,"forecast-caution","Holdout band coverage was weak; use as a stress-test input, not a guarantee.",1395,817,335,68,13,C.muted);
footer(s,9,"Final Forecast Report; forecast_next12.csv");
notes(s,["The modelled 2024 total is $7.45M, 152% above 2023. The output carries forward recent momentum and is 73% above the annualised October–December run rate.","The forecast is a retrospective project artifact and the 80% interval is indicative because holdout coverage was weak."],["outputs/forecasts/Final_Forecast_Report.md","outputs/forecasts/forecast_next12.csv","outputs/forecasts/forecast_summary.json"]);
}
// 10 Budget scenarios
{
const s=setupBody(10,"Three scenarios turn the forecast into a planning range","Base budget equals the point forecast; optimistic and pessimistic cases use empirical 80% bounds","ANNUAL BUDGET SCENARIOS");
panel(s,"scenario-panel",140,244,1630,690);panelTitle(s,"scenario-title","2024 annual scenario totals (USD)",176,270,1550);
const order=["pessimistic","base","optimistic"], color={pessimistic:C.pink,base:C.cyan,optimistic:C.blue}, hy=333;
text(s,"scenario-table-h1","SCENARIO",178,hy,300,28,12,C.muted,{bold:true});text(s,"scenario-table-h2","NET REVENUE",650,hy,260,28,12,C.muted,{bold:true,align:"right"});text(s,"scenario-table-h3","COGS",970,hy,220,28,12,C.muted,{bold:true,align:"right"});text(s,"scenario-table-h4","GROSS PROFIT",1245,hy,260,28,12,C.muted,{bold:true,align:"right"});text(s,"scenario-table-h5","MARGIN",1530,hy,190,28,12,C.muted,{bold:true,align:"right"});rule(s,"scenario-table-head-rule",178,371,1540,2,C.line);
order.forEach((key,i)=>{const r=scenarios.find(x=>x.scenario===key),yy=396+i*126;text(s,"scenario-row-name-"+i,key.toUpperCase(),178,yy,300,38,16,color[key],{bold:true,valign:"middle"});rect(s,"scenario-row-bar-"+i,178,yy+51,num(r.revenue_budget)/8.5e6*370,13,color[key]);text(s,"scenario-row-rev-"+i,moneyM(num(r.revenue_budget),2),650,yy,260,38,18,C.white,{bold:true,align:"right",valign:"middle"});text(s,"scenario-row-cogs-"+i,moneyM(num(r.cogs_budget),2),970,yy,220,38,17,C.muted,{align:"right",valign:"middle"});text(s,"scenario-row-gp-"+i,moneyM(num(r.gross_profit_budget),2),1245,yy,260,38,18,C.white,{bold:true,align:"right",valign:"middle"});text(s,"scenario-row-margin-"+i,pct(num(r.gross_margin)*100),1530,yy,190,38,18,color[key],{bold:true,align:"right",valign:"middle"});if(i<2)rule(s,"scenario-row-separator-"+i,178,yy+91,1540,1,"#2B3E58/75");});
panel(s,"scenario-assumptions",178,796,1540,105,C.panel2);text(s,"scenario-assumption-text","Revenue range follows the forecast’s empirical 80% bounds. COGS uses historical complete-month cost-ratio quantiles. No discretionary growth uplift or extra return deduction is added.",202,819,1490,62,14,C.muted);
footer(s,10,"Budget Planning Report; annual_budget_scenarios.csv; budget assumptions");
notes(s,["Read the scenarios as a range for discussion, not a probability distribution or an approved operating budget. The base case makes no unsupported management uplift.","The COGS ratios come from historical monthly quantiles. Returns are already deducted in the Net Revenue target, so the budget does not apply a second return shock."],["outputs/budget/Budget_Planning_Report.md","outputs/budget/annual_budget_scenarios.csv","docs/assumptions.md","docs/revenue_policy.md"]);
}
// 11 Backtest and planning response
{
const s=setupBody(11,"The 2023 pseudo-budget beat actuals by 13.2%, mostly in Q4","This is a model backtest, not a comparison with an approved operating budget","BACKTEST & PLANNING RESPONSE");
panel(s,"backtest-q-panel",140,244,1050,690);panelTitle(s,"backtest-q-title","Quarterly variance vs pseudo-budget",176,270,980);
const baseY=700,cx=210,cw=900,scale=250/36;rule(s,"backtest-zero-line",cx,baseY,cw,2,"#75869C");
qback.forEach((r,i)=>{const val=num(r.variance_pct),x=cx+80+i*205,bh=Math.abs(val)*scale,y=val>=0?baseY-bh:baseY;rect(s,"backtest-q-bar-"+i,x,y,96,Math.max(4,bh),val>=0?C.cyan:C.pink);text(s,"backtest-q-label-"+i,"Q"+r.quarter,x-5,baseY+14,106,28,14,C.white,{bold:true,align:"center"});text(s,"backtest-q-val-"+i,(val>=0?"+":"")+pct(val),x-15,val>=0?y-35:baseY+bh+4,126,26,14,val>=0?C.cyan:C.pink,{bold:true,align:"center"});});
text(s,"backtest-q-caption","Quarterly variance is largest in Q4",180,833,900,34,16,C.muted);
panel(s,"backtest-total-panel",1220,244,550,690,C.panel2);panelTitle(s,"backtest-total-title","2023 full-year result",1255,270,480);
text(s,"backtest-actual-label","Actual Net Revenue",1255,328,250,26,13,C.muted,{bold:true});text(s,"backtest-actual-value",moneyM(num(annualBack.actual_revenue),2),1255,360,460,50,29,C.white,{bold:true});
text(s,"backtest-budget-label","Pre-year pseudo-budget",1255,430,280,26,13,C.muted,{bold:true});text(s,"backtest-budget-value",moneyM(num(annualBack.budget_revenue),2),1255,462,460,42,22,C.muted,{bold:true});
rule(s,"backtest-total-rule",1255,523,465,1,C.line);text(s,"backtest-variance","+"+moneyK(num(annualBack.variance))+"  |  +"+pct(num(annualBack.variance_pct))+" variance",1255,551,465,42,18,C.cyan,{bold:true});
text(s,"backtest-achievement",pct(num(annualBack.budget_achievement_pct))+" budget achievement",1255,605,465,34,15,C.white);
text(s,"backtest-response-title","Planning response",1255,692,465,28,14,C.amber,{bold:true});
text(s,"backtest-response","Stress-test the momentum assumption, keep scenario inputs visible, and refresh against real trading data before committing a budget.",1255,730,465,120,15,C.muted);
footer(s,11,"Budget Planning Report; backtest_annual.csv; backtest_quarterly.csv");
notes(s,["The pseudo-budget was created before 2023 using data through December 2022; no approved historical budget was supplied.","The annual variance was +13.2%, with most of the gap arising in Q4. The modelled budget should not be described as an operating-plan variance."],["outputs/budget/Budget_Planning_Report.md","outputs/budget/backtest_annual.csv","outputs/budget/backtest_quarterly.csv"]);
}
// 12 Power BI Executive Overview
{
const s=setupBody(12,"Executive Overview","Presentation view of Power BI page 1 of 5, populated from the validated project outputs","POWER BI REPORT");
metric(s,"pbi-exec-rev",140,240,385,"2023 Net Revenue","$2.96M","+103% vs 2022",C.cyan);metric(s,"pbi-exec-gp",555,240,385,"2023 Gross Profit","$1.54M","Historical actual",C.pink);metric(s,"pbi-exec-margin",970,240,385,"Gross Margin","51.9%","2023",C.amber);metric(s,"pbi-exec-window",1385,240,385,"Complete window","59 months","Feb 2019–Dec 2023",C.mint);
panel(s,"pbi-exec-chart-panel",140,424,1630,510);panelTitle(s,"pbi-exec-chart-title","Annual Net Revenue and Gross Profit",176,448,1540);
const bottom=830,max=3.2e6,x0=260,step=340,bw=94;yearly.forEach((r,i)=>{const rev=num(r.net_revenue),gp=num(r.gross_profit),x=x0+i*step,h1=rev/max*300,h2=gp/max*300;rect(s,"pbi-exec-revbar-"+i,x,bottom-h1,bw,h1,C.cyan);rect(s,"pbi-exec-gpbar-"+i,x+bw+12,bottom-h2,bw,h2,C.pink);text(s,"pbi-exec-revlabel-"+i,moneyM(rev,2),x-12,bottom-h1-29,bw+22,22,11,C.white,{bold:true,align:"center"});text(s,"pbi-exec-gplabel-"+i,moneyM(gp,2),x+bw,bottom-h2-29,bw+30,22,11,C.white,{bold:true,align:"center"});text(s,"pbi-exec-year-"+i,r.y,x-4,bottom+11,bw*2+32,26,12,C.muted,{align:"center"});});
rect(s,"pbi-exec-legend-rev",1210,474,16,16,C.cyan);text(s,"pbi-exec-legend-rev-label","Net Revenue",1235,469,170,25,12,C.muted);rect(s,"pbi-exec-legend-gp",1410,474,16,16,C.pink);text(s,"pbi-exec-legend-gp-label","Gross Profit",1435,469,190,25,12,C.muted);
footer(s,12,"PBIX Executive Overview; yearly_financials.csv; Financial Analysis Report","POWER BI | EXECUTIVE OVERVIEW");
notes(s,["This is the executive page in presentation form. The four KPIs use the project’s reconciled definitions; yearly columns show full-year actuals through 2023.","The supplied PBIX includes KPI cards and annual revenue/profit visuals; the KPI values are populated here from the financial report."],["E-commerce_dashboard.pbix — Executive Overview","outputs/financial/yearly_financials.csv","outputs/financial/Financial_Analysis_Report.md"]);
}
// 13 Power BI Revenue & Profitability
{
const s=setupBody(13,"Revenue & Profitability","Presentation view of Power BI page 2 of 5, using chronological 2023 months","POWER BI REPORT");
panel(s,"pbi-monthly-chart-panel",140,244,1245,690);panelTitle(s,"pbi-monthly-chart-title","2023 Net Revenue and Gross Profit by month",176,270,1172);
const vals=monthly.map(r=>({month:r.month.slice(5),rev:num(r.net_revenue),gp:num(r.gross_profit)})),base=838,max=320000,step=92,bw=24,start=222;
rule(s,"pbi-monthly-baseline",start-20,base,1132,2,"#73849B");
vals.forEach((r,i)=>{const x=start+i*step,h1=r.rev/max*450,h2=r.gp/max*450;rect(s,"pbi-monthly-rev-"+i,x,base-h1,bw,h1,C.cyan);rect(s,"pbi-monthly-gp-"+i,x+bw+6,base-h2,bw,h2,C.pink);text(s,"pbi-monthly-label-"+i,r.month,x-8,base+12,68,22,10,C.muted,{align:"center"});});
rect(s,"pbi-monthly-legend-1",180,322,15,15,C.cyan);text(s,"pbi-monthly-legend-1-label","Net Revenue",202,317,150,24,11,C.muted);rect(s,"pbi-monthly-legend-2",370,322,15,15,C.pink);text(s,"pbi-monthly-legend-2-label","Gross Profit",392,317,150,24,11,C.muted);
panel(s,"pbi-monthly-margin-panel",1415,244,355,690,C.panel2);panelTitle(s,"pbi-monthly-margin-title","Margin",1450,270,285);
text(s,"pbi-monthly-margin-value","51.9%",1450,336,280,66,36,C.cyan,{bold:true});text(s,"pbi-monthly-margin-caption","2023 full-year gross margin",1450,411,280,50,14,C.muted);rule(s,"pbi-monthly-margin-rule",1450,493,280,1,C.line);
text(s,"pbi-monthly-margin-note","Net Revenue = Gross Sales less cancelled and returned sales. Gross Profit = Net Revenue less COGS.",1450,521,280,128,15,C.white);
text(s,"pbi-monthly-pbi-note","The supplied PBIX month-name chart omits year context; the lower table area also rendered blank in Desktop.",1450,713,280,142,13,C.amber);
footer(s,13,"PBIX Revenue & Profitability; monthly_financials_reference.csv; Financial Analysis Report","POWER BI | REVENUE & PROFITABILITY");
notes(s,["The supplied page has a monthly line visual and a gross-margin card. Its month-name axis does not show the year, so this presentation view uses the chronological 2023 export.","The lower table area appeared blank in the supplied PBIX when inspected in Power BI Desktop; this slide uses the project monthly financial export instead."],["E-commerce_dashboard.pbix — Revenue & Profitability","outputs/financial/monthly_financials_reference.csv","outputs/financial/Financial_Analysis_Report.md"]);
}
// 14 Power BI Category & Department
{
const s=setupBody(14,"Category & Department","Presentation view of Power BI page 3 of 5, with aggregate category and department economics","POWER BI REPORT");
panel(s,"pbi-cat-chart-panel",140,244,1010,690);panelTitle(s,"pbi-cat-chart-title","Top categories by Net Revenue",176,270,940);
const topCats=[...categories].sort((a,b)=>num(b.net_revenue)-num(a.net_revenue)).slice(0,7);
drawHorizontalBars(s,"pbi-cat-bars",topCats.map(r=>({category:r.category,value:num(r.net_revenue),label:moneyK(num(r.net_revenue)),color:r.category==="Outerwear & Coats"?C.cyan:C.blue})),178,330,940,72,700000,{fontSize:12,valueSize:12});
panel(s,"pbi-dept-panel",1180,244,590,690,C.panel2);panelTitle(s,"pbi-dept-title","Department comparison",1215,270,520);
departments.forEach((r,i)=>{const yy=338+i*112,col=i===0?C.cyan:C.pink;text(s,"pbi-dept-name-"+i,r.department,1215,yy,230,28,16,C.white,{bold:true});text(s,"pbi-dept-revenue-"+i,moneyM(num(r.net_revenue),2)+" Net Revenue",1215,yy+35,460,24,14,C.muted);rect(s,"pbi-dept-track-"+i,1215,yy+72,420,22,"#17283F");rect(s,"pbi-dept-bar-"+i,1215,yy+72,420*num(r["margin_%"])/65,22,col);text(s,"pbi-dept-margin-"+i,pct(num(r["margin_%"]))+" margin",1215,yy+100,420,28,14,col,{bold:true,align:"right"});});
rule(s,"pbi-dept-divider",1215,574,500,1,C.line);text(s,"pbi-dept-margin-extremes","Category margin spans 37.5%–62.1%.",1215,607,490,34,16,C.white,{bold:true});
text(s,"pbi-dept-python-note","Python scatter visual in the supplied PBIX shows an error because Python visuals are not enabled.",1215,684,490,105,14,C.amber);
text(s,"pbi-dept-grain-note","Category and department values are aggregate totals, not monthly trends.",1215,814,490,55,13,C.muted);
footer(s,14,"PBIX Category & Department; category_performance.csv; department_performance.csv","POWER BI | CATEGORY & DEPARTMENT");
notes(s,["The supplied category page shows a revenue/profit comparison and a category table. This presentation view adds department margin comparison from the matching project export.","The embedded Python scatter visual displayed an environment error: Python visuals are not enabled. The category and department data are aggregate totals, not month-level facts."],["E-commerce_dashboard.pbix — Category & Department","outputs/financial/category_performance.csv","outputs/financial/department_performance.csv"]);
}
// 15 Power BI Forecast & Annual Budget
{
const s=setupBody(15,"Forecast & Annual Budget","Presentation view of Power BI page 4 of 5; modelled horizon Jan–Dec 2024","POWER BI REPORT");
panel(s,"pbi-budget-chart-panel",140,244,1195,690);panelTitle(s,"pbi-budget-chart-title","Base monthly forecast and 80% interval",176,270,1128);
const base=838,max=1e6,step=89,start=222,bw=28;rule(s,"pbi-budget-baseline",start-18,base,1082,2,"#71839C");
forecast.forEach((r,i)=>{const v=num(r.forecast),lo=num(r.lower_80),hi=num(r.upper_80),x=start+i*step,yv=base-v/max*440,yl=base-lo/max*440,yh=base-hi/max*440;rect(s,"pbi-budget-bar-"+i,x,yv,bw,base-yv,C.blue);rect(s,"pbi-budget-range-"+i,x+bw/2-2,yh,4,yl-yh,C.cyan);text(s,"pbi-budget-month-"+i,r.month.slice(5),x-18,base+12,64,22,10,C.muted,{align:"center"});});
rect(s,"pbi-budget-legend-1",180,320,15,15,C.blue);text(s,"pbi-budget-legend-1-label","Forecast",202,315,120,24,11,C.muted);rect(s,"pbi-budget-legend-2",345,320,15,15,C.cyan);text(s,"pbi-budget-legend-2-label","80% bounds (indicative)",367,315,250,24,11,C.muted);
panel(s,"pbi-budget-side-panel",1365,244,405,690,C.panel2);panelTitle(s,"pbi-budget-side-title","Scenario totals",1400,270,335);
const order=["pessimistic","base","optimistic"], col={pessimistic:C.pink,base:C.cyan,optimistic:C.blue};
order.forEach((key,i)=>{const r=scenarios.find(x=>x.scenario===key),yy=332+i*145;text(s,"pbi-budget-scenario-name-"+i,key.toUpperCase(),1400,yy,310,24,12,col[key],{bold:true});text(s,"pbi-budget-scenario-value-"+i,moneyM(num(r.revenue_budget),2),1400,yy+35,310,43,23,C.white,{bold:true});text(s,"pbi-budget-scenario-margin-"+i,"Margin "+pct(num(r.gross_margin)*100),1400,yy+83,310,25,13,C.muted);if(i<2)rule(s,"pbi-budget-scenario-rule-"+i,1400,yy+121,310,1,C.line);});
footer(s,15,"PBIX Forecast & Annual Budget; forecast_next12.csv; annual_budget_scenarios.csv","POWER BI | FORECAST & ANNUAL BUDGET");
notes(s,["The supplied report page includes a scenario slicer and monthly forecast visuals. This slide uses the point forecast with its 80% bounds and summarizes the annual scenarios.","This horizon is Jan–Dec 2024, a retrospective project output. The intervals are indicative because holdout coverage was weak."],["E-commerce_dashboard.pbix — Forecast & Annual Budget","outputs/forecasts/forecast_next12.csv","outputs/budget/annual_budget_scenarios.csv","outputs/forecasts/Final_Forecast_Report.md"]);
}
// 16 Power BI Backtest & Model Reliability
{
const s=setupBody(16,"Budget Backtest & Model Reliability","Presentation view of Power BI page 5 of 5; keep the pseudo-budget and holdout limits visible","POWER BI REPORT");
panel(s,"pbi-backtest-chart-panel",140,244,1050,690);panelTitle(s,"pbi-backtest-chart-title","Quarterly actual vs pseudo-budget variance",176,270,980);
const base=763,cx=215,group=218,scale=230/1.1e6;rule(s,"pbi-backtest-base",cx-12,base,900,2,"#71839C");
qback.forEach((r,i)=>{const a=num(r.actual_revenue),b=num(r.budget_revenue),x=cx+i*group,ha=a*scale,hb=b*scale;rect(s,"pbi-backtest-budget-"+i,x,base-hb,63,hb,C.blue);rect(s,"pbi-backtest-actual-"+i,x+72,base-ha,63,ha,C.cyan);text(s,"pbi-backtest-quarter-"+i,"Q"+r.quarter,x-1,base+14,140,24,13,C.white,{bold:true,align:"center"});text(s,"pbi-backtest-variance-"+i,(num(r.variance_pct)>=0?"+":"")+pct(num(r.variance_pct)),x-5,base-ha-31,152,24,12,num(r.variance_pct)>=0?C.cyan:C.pink,{bold:true,align:"center"});});
rect(s,"pbi-backtest-legend-budget",180,326,16,16,C.blue);text(s,"pbi-backtest-legend-budget-label","Pseudo-budget",204,321,160,25,12,C.muted);rect(s,"pbi-backtest-legend-actual",370,326,16,16,C.cyan);text(s,"pbi-backtest-legend-actual-label","Actual",394,321,120,25,12,C.muted);
panel(s,"pbi-reliability-panel",1220,244,550,690,C.panel2);panelTitle(s,"pbi-reliability-title","Annual result & model checks",1255,270,480);
text(s,"pbi-backtest-annual","2023 actual  "+moneyM(num(annualBack.actual_revenue),2),1255,329,465,36,19,C.white,{bold:true});
text(s,"pbi-backtest-annual-budget","Pseudo-budget  "+moneyM(num(annualBack.budget_revenue),2),1255,377,465,32,15,C.muted);
text(s,"pbi-backtest-annual-var","Variance  +"+pct(num(annualBack.variance_pct))+"  |  Achievement  "+pct(num(annualBack.budget_achievement_pct)),1255,420,465,38,15,C.cyan,{bold:true});
rule(s,"pbi-backtest-divider",1255,477,465,1,C.line);text(s,"pbi-holdout-title","Forecast holdout",1255,505,465,25,14,C.amber,{bold:true});
text(s,"pbi-holdout-result","MAPE 14.1%  |  Bias −15.8%\n80% interval coverage 17%\nOne six-month origin",1255,544,465,106,16,C.white,{bold:true});
rule(s,"pbi-backtest-divider-2",1255,678,465,1,C.line);text(s,"pbi-reliability-action","Scenario planning aid only; not an approved budget or a statistical guarantee.",1255,707,465,75,15,C.muted);
footer(s,16,"PBIX Backtest & Model Reliability; backtest files; Final Forecast Report","POWER BI | BACKTEST & RELIABILITY");
notes(s,["The Power BI page combines annual values, quarterly actual-versus-budget comparison and model diagnostics. The budget shown is a pseudo-budget because no approved 2023 plan exists.","The final holdout is materially less accurate than cross-validation and interval coverage is weak. Keep this limitation attached to planning discussions."],["E-commerce_dashboard.pbix — Budget Backtest & Model Reliability","outputs/budget/backtest_annual.csv","outputs/budget/backtest_quarterly.csv","outputs/forecasts/Final_Forecast_Report.md"]);
}
for(let i=0;i<slides.length;i++){const b=await presentation.export({slide:slides[i],format:"png",scale:1});await fs.writeFile(path.join(BUILD,"slide-"+String(i+1).padStart(2,"0")+".png"),new Uint8Array(await b.arrayBuffer()));}
const montage=await presentation.export({format:"webp",montage:true,scale:.25});await fs.writeFile(path.join(BUILD,"montage.webp"),new Uint8Array(await montage.arrayBuffer()));
await (await PresentationFile.exportPptx(presentation)).save(CANDIDATE);
const req={approvedFixedTemplateSlideCount:16,sourceTemplatePath:TEMPLATE};
const fontPolicy={basis:"design",families:[FONT]};
const result=await finalizePresentation({...req,workspaceDir:ROOT,candidatePath:CANDIDATE,finalPath:FINAL,pythonExecutable:"C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1209-1414-0_26.1209.1414.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe",integrityValidatorPath:path.join(SKILL_DIR,"container_tools","inspect_presentation_package_integrity.py"),layoutValidatorPath:path.join(SKILL_DIR,"container_tools","inspect_presentation_layout_geometry.py"),layoutArgs:["--expected-slide-size-emu","18288000,10287000","--validate-bullet-geometry"],fontPolicy,verifyArtifactToolImport:true,receiptPath:path.join(BUILD,"validation.json")});
console.log(JSON.stringify({final:FINAL,slides:slides.length,finalizer:result},null,2));
