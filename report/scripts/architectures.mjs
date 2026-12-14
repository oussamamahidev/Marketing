import {instance} from '@viz-js/viz';
import fs from 'node:fs';
const viz=await instance();
const views=[
['Market|Seller|Customer|Advertising','Maroc Affiliate|Catalog|Stock|Orders|Delivery|CRM|Wallet','Marketing project|Assistant','0-3 offer|3-4 variants|1-5 order|4-5 reserve|5-6 route|5-7 follow up|6-8 settlement|0-9 request|9-2 approved intent|5-9 outcomes'],
['Reference process|Seller|Shop records|Ads Manager|Manual comparison','Proposed process|Seller review|Assistant|Commerce reads|Paused creation','0-1 consult|0-2 configure|1-3 outcomes|2-3 reports|4-5 request|5-6 facts|6-5 evidence|5-4 proposal|4-7 confirm'],
['Host|Browser|Identity','Marketing API|FastAPI|Use cases|LangGraph|Adapters','Data|PostgreSQL|Redis','External|Commerce|LLM|Meta bridge','1-0 session|0-2 HTTPS|2-3 command|3-4 inference|4-5 provider port|3-5 integration|3-6 SQL|2-7 limits|5-8 reads|5-9 JSON|5-10 tools'],
['Actors|Seller|Approver|Administrator','System|Marketing assistant','Platform|Identity|Commerce','Providers|Meta|Language model','0-3 select and inspect|1-3 decide|2-3 block writes|4-3 trusted claims|5-3 business facts|3-6 advertising|3-7 draft request'],
['Client|React browser','Processes|FastAPI|Celery Beat|Celery worker','Stores|Redis|PostgreSQL','Providers|External APIs','0-1 REST and SSE|1-4 admission|2-4 schedule|4-3 queued IDs|1-5 transactions|3-5 snapshots|3-6 read|1-6 HTTP'],
['API process|Routes|Identity dependency|Proposal services|Creation graph|Approval policy|Publish service','Ports|Repositories|Provider|MetaAdsGateway','0-1 authenticate|0-2 request|2-3 generate|3-7 infer|2-6 save|0-4 review|0-5 publish|5-4 validate|5-6 commit|5-8 paused create'],
['Presentation|FastAPI|Celery','Application|Commands|Queries','Domain|Policies|Ports','Infrastructure|Repositories|Gateways','0-2 invoke|0-3 read|1-2 dispatch|2-4 enforce|2-5 depend|3-6 scoped reads|6-5 implement|7-5 implement|0-7 compose'],
['Upstream|Identity|Catalog|Inventory|Content Hub|Orders','Advertising|Principal|Product context|Cohort|Campaign','Downstream|Meta adapter','0-5 claims|1-6 product|2-6 stock|3-6 creative|4-7 deliveries|5-8 scope|6-8 facts|7-8 metrics|8-9 intent'],
['Application|Authorized input|Evidence','Orchestration|Creation graph|Analysis graph|Validator','Inference|Provider port|LLM','Results|Draft|Advice','0-2 proposal|1-3 metrics|2-5 strategy|3-5 diagnosis|5-6 JSON request|6-4 candidate|4-7 approved schema|4-8 grounded'],
['Input|Account|Product and creative|Goal and budget','Workflow|Context loader|Eligibility|Strategy|Validation','Storage|Draft repository','0-3 scope|1-3 lookup|2-4 constraints|3-4 facts|4-5 eligible|5-6 candidate|6-5 bounded retry|6-7 accepted'],
['Decision|Proposal|SHA256|Human reviewer','Authority|Approval row|Policy checks|Write control','Effect|Execution|Paused request','0-1 canonical fields|1-3 digest|2-3 explicit decision|3-4 version and expiry|4-6 eligible|5-7 permit|6-7 claim'],
['API|Scoped account link|Resolver','Direct reads|GraphReads|Graph API','Bridge path|MetaAdsGateway|HTTP tools bridge','0-1 opaque reference|1-2 credential|2-3 GET only|1-4 via client|4-5 POST tools'],
['Connections|Meta connection|Account link','PostgreSQL|Draft|Approval|Execution|Receipt|Snapshots|Recommendation','0-1 account|1-2 scoped reference|2-3 revision|3-4 grant|4-5 key|2-6 observation|6-7 evidence'],
['Scheduling|Beat|Redis broker','Tasks|Page targets|Sync one bucket|Redis lease','IO|PostgreSQL|Meta insights|Orders','0-1 timer|1-2 queued scan|2-1 IDs|1-3 delivery|3-4 compare lease|3-5 deduplicate|3-6 read|3-7 cohort'],
['Source|Meta daily totals|Order cohorts|Cost version','Processing|Latest observation|Period alignment|Exact arithmetic','Read model|Delivery ROAS|Contribution','0-3 select|3-4 spend|1-4 net revenue|4-5 compatible|2-5 estimated cost|5-6 ratio|5-7 centimes'],
['Evidence|Campaign age|Profitability|Inventory','Analysis|Eligibility|Signal|Bounded model|Grounding','Output|Saved advice','0-3 maturity|1-4 metrics|2-4 stock|3-4 eligible|4-5 facts|5-6 structured output|6-7 allowed advice'],
['Browser|Session in memory|Request','API|JWT checks|Redis admission|Capability|Ownership','Protected|Seller rows|Vault','0-1 bearer|1-2 HTTPS|2-3 principal|3-4 accepted|4-5 scope|5-6 SQL predicate|5-7 scoped reference'],
['Runtime|FastAPI|Worker','Instrumentation|Structured logs|OTel spans|Metrics|Error filtering','Optional sinks|Collector|Prometheus|Sentry','0-2 request ID|0-3 trace|1-3 tasks|0-4 counters|0-5 safe event|3-6 OTLP|4-7 scrape|5-8 HTTPS'],
['Local Docker|Vite|API|Worker|Beat|PostgreSQL|Redis|Alembic','Outside|Host browser|External adapters','7-0 loopback|7-1 REST|1-4 SQL|6-4 migrate|1-5 limits|3-5 publish|5-2 jobs|2-4 save|1-8 optional'],
['Source|Repository','Checks|Python CI|Frontend CI|Image scan','Delivery|Image digest|Staging|Reviewer|Production','0-1 test|0-2 browser|1-3 build|2-3 static image|3-4 accepted|4-5 migrate and smoke|5-6 evidence|6-7 manual promotion']
];
const icons={Redis:'redis',PostgreSQL:'postgresql',Seller:'user',Customer:'user',Browser:'monitor',FastAPI:'server',Repository:'github',Prometheus:'prometheus'};
for(const [idx,view] of views.entries()){
 const id='ARCH-'+String(idx+1).padStart(2,'0');
 const edges=view.pop().split('|');
 let src='direction right\ncolorMode pastel\nstyleMode plain\ntypeface clean\n', dot='digraph G { graph [rankdir=LR,bgcolor="white",fontname="Helvetica",nodesep=.28,ranksep=.36,pad=.10,margin=0];node [shape=box,style="rounded,filled",color="#297168",fontname="Helvetica",fontsize=15,fillcolor="white",fontcolor="#133551"];edge [fontname="Helvetica",fontsize=12,color="#32645F",fontcolor="#164E4A",arrowsize=.7];';
 let n=0;
 view.forEach((group,j)=>{
 const [name,...nodes]=group.split('|');
 src+='G'+j+' [label: "'+name+'", color: '+['blue','green','orange','gray'][j]+'] {\n';
 dot+='subgraph cluster'+j+' {label="'+name+'";fontsize=14;style="rounded,filled";margin=13;color="#BDCED0";fontcolor="#354F62";fillcolor="'+['#EAF1F8','#E3F4EF','#FCF3E0','#F4F1F8'][j]+'";';
 nodes.forEach(label=>{src+='  N'+n+' [label: "'+label+'"'+(icons[label]?', icon: '+icons[label]:'')+']\n';dot+='N'+n+' [label="'+label+'"];';n++});
 src+='}\n';dot+='}';
 });
 for(const edge of edges){const [,a,b,label]=edge.match(/(\d+)-(\d+) (.+)/);if(+a>=n||+b>=n)throw Error(id);src+='N'+a+' > N'+b+': '+label+'\n';dot+='N'+a+' -> N'+b+' [label="'+label+'"];'}
 dot+='}';
 const path='diagrams/eraser/';
 fs.writeFileSync(path+'sources/'+id+'.eraserdiagram',src);
 fs.writeFileSync(path+'exports/'+id+'-local.svg',viz.renderString(dot,{format:'svg'}));
}
