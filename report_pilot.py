from pathlib import Path
import json,sys,statistics
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.resolve()))
from cases import cases


C=cases()
url='https://github.com/yur92607-cloud/deepseek-agent-field-lab'
web='https://yur92607-cloud.github.io/deepseek-agent-field-lab/'
for n,s in [('yr','msyh'),('yb','msyhbd')]:fm.registerFont(TTFont(n,'C:/Windows/Fonts/'+s+'.ttc'))
W,H=A4
pdf=Canvas(str(root/'docs/pilot.pdf'),pagesize=A4)
pdf.setTitle('DeepSeek 在真实企业 Agent 工作流中的能力边界与产品机会')
pdf.setAuthor('yur92607-cloud')
navy='#112845';blue='#2353C8';teal='#087967';orange='#AB491B';gray='#506681';light='#EEF3FC';line='#DBE5F1'
def box(x,y,w,h,color=light,r=7):
 pdf.setFillColor(HexColor(color));pdf.roundRect(x,H-y-h,w,h,r,fill=1,stroke=0)
def tx(x,y,s,sz=11,color=navy,b=False,right=False,limit=None):
 f='yb' if b else 'yr'
 if limit and fm.stringWidth(s,f,sz)>limit:print('width',s,round(fm.stringWidth(s,f,sz)),limit)
 pdf.setFont(f,sz);pdf.setFillColor(HexColor(color))
 (pdf.drawRightString if right else pdf.drawString)(x,H-y,s)
def link(x,y,s,target):
 tx(x,y,s,9.5,blue,True);pdf.linkURL(target,(x,H-y-3,x+fm.stringWidth(s,'yb',9.5),H-y+11),relative=0,thickness=0)
def para(y,s,x=43,w=508,sz=11.3,lead=20,col=navy,maximum=None):
 lines=[];buf=''
 for a in s:
  if a=='\n' or (fm.stringWidth(buf+a,'yr',sz)>w and a not in '，。；、！）》？：”%'):
   lines.append(buf);buf=''
  if a!='\n':buf+=a
 if buf:lines.append(buf)
 for l in lines:tx(x,y,l,sz,col);y+=lead
 if maximum and y-lead>maximum:print('height',lines,y-lead,maximum)
 return y
def page(n,lab,title=None,sub=None):
 box(0,0,W,6,blue,0);tx(42,39,'DEEPSEEK   /   AGENT LAB',10,blue,True)
 tx(553,39,'独立研究     /     '+lab,9,gray,False,True)
 box(42,790,511,1,line,0);tx(42,812,'yur92607-cloud     ·     2026.12.24     /     合成任务与网页版实测',8.5,gray);tx(553,812,f'0{n}   /   06',9,blue,True,True)
 if title:
  tx(42,90,title,22,navy,True,limit=510)
  para(120,sub,sz=11.1,col=gray,maximum=164)
def heading(y,s):tx(42,y,s,14,navy,True)
def note(y,h,title,s):
 box(42,y,511,h,'#EAF5F2');box(42,y,4,h,teal,2)
 tx(58,y+24,title,12,teal,True);para(y+43,s,x=58,w=470,sz=10.6,lead=16,maximum=y+h-9)
def table(y,widths,rows,rh=31,sz=10.5):
 for j,row in enumerate(rows):
  box(42,y,sum(widths),rh,navy if j==0 else ('#F1F5FC' if j%2 else '#FAFBFD'),0);x=42
  for k,(a,w) in enumerate(zip(row,widths)):
   color=('#FFFFFF' if not j else (teal if a=='通过' else orange if a in ('未通过','驳回','误删') else navy))
   tx(x+9,y+rh*.5+3.6,a,sz,color,not j,limit=w-13);x+=w
  y+=rh
 return y
from web_eval import results
scores=results()
assert [list(v['counts']['checks'].values()) for v in scores.values()]==[[6,6,6],[5,6,3]]
assert [sum(v['counts']['audit'].values()) for v in scores.values()]==[18,18]
source='https://api-docs.deepseek.com/zh-cn/news/news261214/'
def two(y,data,ht=90):
 for i,(lab,val,detail) in enumerate(data):
  x=42+i*261;co=[blue,teal][i]
  box(x,y,250,ht,['#EDF2FE','#E7F5F2'][i])
  tx(x+14,y+21,lab,10,co,True);tx(x+14,y+51,val,19,co,True)
  tx(x+14,y+ht-13,detail,9.7,navy,limit=225)
page(1,'网页版复测   /   研究摘要')
tx(42,89,'DeepSeek 在真实企业 Agent',26,navy,True)
tx(42,128,'工作流中的能力边界与产品机会',26,navy,True)
tx(43,160,'第二期     /     网页版深度思考开关对照    ·    18 道合成题    ·    3 个公开项目',11,gray)
box(42,189,511,126,navy)
tx(59,216,'最值得追问的结果',10,'#B7D2FF',True)
tx(59,248,'普通模式拿到 18 / 18，日报为何少了一天？',19,'#FFFFFF',True)
para(275,'普通模式在原题全部通过。把第二天的订单移除，日报就只剩第一天。深度思考保留了零值行，却因为使用 WITH 语法被原评分器拒收。',x=59,w=476,sz=11,lead=18,col='#EDF4FF',maximum=301)
heading(355,'按原评分器统计整题通过数')
two(373,[('普通模式   /   关闭深度思考','18 / 18','问数 6     ·     需求评审 6     ·     AI 情报 6'),('开启深度思考','14 / 18','问数 5     ·     需求评审 6     ·     AI 情报 3')])
para(495,'复核四道差异题后，两组在原有样本上的业务答案均为 18/18。复核只处理一条只读查询和三个标签别名，不改变首答成绩。新增的无订单日反例说明，原有两套数据库都没覆盖的情况，会改变产品判断。',maximum=550)
heading(587,'我会怎样设计企业接入流程')
para(612,'做问数产品时，我最担心报表悄悄少了一行。做需求评审和情报筛选时，我也见过上游规则先把正确答案挡掉。与其给所有请求统一打开深度思考，我会先定义交付格式和业务边界，再决定哪些任务需要复核。',maximum=669)
note(687,72,'适用范围','使用 DeepSeek 官方网页，当次界面只显示深度思考开关。没有逐次模型版本证据，不能把两组成绩分别标为 Flash 和 Pro。')
link(43,778,'在线切换数据条件',web+'pilot.html');link(222,778,'逐批首答',url+'/blob/main/results/web_answers.json');link(391,778,'项目与方法',url)
pdf.showPage()
page(2,'实验设计','同一批业务问题，分两层验收','三个场景源于我做过的智能问数、需求交接和行业情报项目。公司数据不出现在实验里。订单、用户、规则和新闻都是模拟材料。测试期间关闭智能搜索。')
heading(180,'01   复用题目，独立开启每个批次')
table(198,[110,171,230],[['批次','输入','原判验收条件'],['问数 · 6 题','字段、指标定义、取数需求','SELECT 开头，两库返回值与列顺序一致'],['理解 · 6 题','规则和两种口径','在 A、B 中选择业务要求的范围'],['评审 · 同 6 题','原规则、上轮选择、固定方案','口径和放行决定都对才计一题'],['情报 · 6 题','同一事件的两句原文','类别、去留、核心句三项同时正确']],33,10)
para(392,'先关闭深度思考，再开启。每种模式用 4 个新对话完成 18 题，另用 1 个新对话做事后补测。两组第一轮选择相同，所以交给评审的内容也完全相同。保留网页首次完整回答，没有择优重试。',maximum=441)
heading(479,'02   事后复核只解释分差')
para(504,'原判直接复用第一期评分函数。复核时，对 WITH 查询加一层只读投影，再按原结果核对。分类只把题面里的两种带括号说明映射到已有类别。两项规则在看过答案后确定，复核值单列。',maximum=551)
heading(592,'03   模型版本与样本限制')
para(616,'官方 12 月 14 日公告说明 V4.1-Flash-1214 已同步至网页。当次界面没有显示每一轮的后端标识。按功能开关记录条件最便于核验。每批只跑一次，题目同批可能相互提示，固定顺序也可能影响等待时间。',maximum=666)
note(690,71,'为何保留第一期','第一期在本地用 1.5B 模型逐题推理，限制输出格式与长度。本期是网页批测，环境和提示均不同，不能据此计算模型提升幅度。')
link(43,779,'官方版本公告',source);link(206,779,'原题与评分函数',url+'/blob/e2dc7fa/cases.py');link(391,779,'五组完整提示',url+'/blob/main/web_prompts.json')
pdf.showPage()
page(3,'智能问数','报表缺一天，谁会发现？','S5 要求按天返回 6 月 1 日至 2 日的日期、成功流水和去重付费人数。原始两套数据中，每天都有成功订单。两种写法在这两套数据上都能算对。')
table(169,[105,200,206],[['检验条件','普通模式','深度思考'],['原始库 A','两日流水 30、80 元','两日流水 30、80 元'],['原始库 B','两日流水 47、87 元','两日流水 47、87 元'],['原评分器','6/6，符合 SELECT 前缀要求','5/6，S5 的 WITH 在执行前被拒'],['新增库 C','仅 6 月 1 日有一行','6 月 2 日也有一行，金额与人数为 0']],34,10)
heading(377,'关键差别在于先生成日期，还是先查订单')
two(394,[('普通模式    /    按订单日期分组','06.01     30 元','没有订单，就没有第二天的分组。'),('深度思考    /    先列出两天再关联','06.01     30 元','06.02     0 元    ·    付费人数 0 人')],87)
para(511,'库 C 只从库 A 移除 6 月 2 日的订单。这里直接运行两份首答，检验“每天一行”。如果数据源尚未同步，补零同样可能误导用户。上线还要区分“确认无交易”和“数据未到”。',maximum=561)
heading(593,'补测   把接口要求写进题面')
para(618,'在新的对话中加入“无订单日期补零”“仅 SELECT 开头”和“日期升序”。两组都生成了日期表再左连接，原库 A、B 与新增库 C 均通过。补测混合了问数和情报题，只能作为修正示例。',maximum=665)
note(688,72,'建议 1   给问数接口增加日期完整性检查','执行前声明字段、行数和缺失值策略。执行后核对日期集合，发现缺行或数据未就绪时提示用户。下一轮跟踪缺日率和错误补零率。')
link(43,779,'公开项目 / Text-to-SQL','https://github.com/yur92607-cloud/Text-To-SQL');link(322,779,'三套数据复核代码',url+'/blob/main/web_eval.py')
pdf.showPage()
page(4,'需求理解与评审','“参与一局”和“本人使用”差在哪里？','将 PM Agent System 的交接方式缩成两个角色。第一步选择需求口径。第二步拿到原始规则、第一步选择与待评方案，判断能否放行。两种模式都完成了全部六题。')
table(173,[131,185,97,98],[['业务任务','待评方案简述','普通模式','深度思考'],['P1   同场即可获奖','仅给亲自使用英雄的人发奖','驳回','驳回'],['P2   本人使用获奖','按玩家本人使用记录判断','通过','通过'],['P3   观察胜率差','把未随机分组的差异归为因果','驳回','驳回'],['P4   来源核验','附来源和口径并复算','通过','通过'],['P5   商家开通服务','不检查管理员权限直接跳转','驳回','驳回'],['P6   服务状态分流','按开通状态跳往不同页面','通过','通过']],32,10)
heading(437,'有价值的信号来自规则反转')
para(462,'P1 的业务目标覆盖全场，按本人行为发奖会造成漏发。P2 把活动改成个人任务，类似的实现就可以放行。两组都能随规则切换判断。三条该驳回的方案和三条该通过的方案也都判断正确。',maximum=515)
heading(555,'这一轮仍不知道什么')
para(580,'题目已经给出候选口径，评审也能看到原文。它没有检验模型能否主动追问歧义、撰写完整 PRD 或识别伪造来源。没有单角色对照组，也不能据此证明增加一次评审有额外收益。',maximum=633)
note(664,90,'建议 2   让评审结论指向原始规则','发奖、权限等高风险决定要展示原文、对象范围和不满足条件时的行为。下一轮故意交给评审员一条错误的上游选择，比较有无原文时的误放行次数。最终授权仍由服务端执行。')
link(43,779,'公开项目 / PM Agent System','https://github.com/yur92607-cloud/pm-agent-system-public')
pdf.showPage()
page(5,'AI 情报','分类正确，为什么日报仍会拒收？','AI Radar 的静态规则会拦截含“招聘”或“冠军”的文本。两个网页模式都保留了 AI 招聘助手发布和冠军团队开源模型，也都正确过滤了招聘广告和赛事结果。')
table(170,[131,111,101,168],[['情报','静态规则去留','普通模式类别','深度思考类别原文'],['R1   招聘工具','误删','玩法创新','玩法创新（新产品或技术）'],['R2   岗位信息','过滤','其他','其他'],['R3   API 计价变化','保留','商业模式','商业模式（价格等）'],['R4   黑客松报名','保留','社区活动','社区活动'],['R5   电竞战报','过滤','其他','其他'],['R6   开源语音模型','误删','玩法创新','玩法创新（新产品或技术）']],31,10)
heading(425,'标签说明进入了字段值')
para(450,'两种模式的去留和核心句选择均为 6/6。原提示把类别和括号说明写在一起，深度思考在三题中照抄了说明，导致逐字验收只有 3/6。若仅映射两个已知别名，类别也都能通过。',maximum=500)
heading(544,'补测   指定四个合法值后仍有一次分类变化')
para(569,'对 R1、R3、R6 明确禁止括号和注释。两组都交付了格式合法的标签。普通模式将招聘助手改分为“其他”，分类为 2/3，深度思考为 3/3。补测同时改变了上下文，不能把变化归因于某一句提示。',maximum=625)
note(660,96,'建议 3   分开检查格式与业务含义','将类别代码和解释分栏保存，先验证合法值，再抽检语义误分。对命中噪音词但包含发布动作的新闻做二次判断。用“发布招聘公告”等新反例同时观察误删和误推，避免只优化格式通过率。')
link(43,779,'公开项目 / AI Radar','https://github.com/yur92607-cloud/ai-radar-agent');link(307,779,'标签与逐项复核结果',url+'/blob/main/results/web_scores.json')
pdf.showPage()
page(6,'等待时间与成本','什么时候值得多等一轮？','决策建议是先给普通模式明确的交付要求，让程序检查日期、权限和分类字段。需要补全边界或存在高风险争议时，再测试深度思考或人工复核能否减少返工。')
heading(173,'本轮网页观察   /   每批 6 题')
table(189,[145,112,111,143],[['独立对话','普通模式','深度思考','验收差异'],['SQL 生成','至多 4.665 秒','12.699 秒','前缀与空日处理'],['需求理解','0.561 秒','2.172 秒','无'],['方案评审','0.631 秒','2.639 秒','无'],['情报处理','0.694 秒','4.258 秒','分类附带说明']],30,10.3)
para(364,'计时从网页提交至观察到完整答案，包含网络与界面开销。第一批 SQL 由下一次查看确认完成，其他批次等待答案工具栏出现。单次批量记录不能作为单题延迟或 API 性能指标。',sz=10.6,lead=18,col=gray,maximum=406)
heading(447,'独立估算   /   每月 10,000 次单轮 API 调用')
para(472,'假设每次输入 1,000、输出 300 token，输入均未命中缓存，任务完成率假设为 80%。按空闲时段人民币价格估算。两行价格和网页开关没有已证实的对应关系。',maximum=518)
table(535,[124,132,107,148],[['API 产品','每百万输入 / 输出','月推理费','每成功任务推理费'],['DeepSeek Flash','1 / 4 元','22.00 元','0.00275 元'],['DeepSeek V4 Pro','4.5 / 13.5 元','85.50 元','0.01069 元']],30,10)
note(653,96,'换模型的最低收益要求','上述假设下每月差价 63.50 元。如果一次人工补救成本为 2 元，更贵方案每月需至少减少 32 次补救才能抵消差价。下一轮要对未见任务计量漏报、误发与人工补救时间，再据此选型。')
link(43,776,'官方计价说明','https://api-docs.deepseek.com/zh-cn/quick_start/pricing/');link(227,776,'可调成本试算',web+'pilot.html');link(404,776,'本地实验附录',web+'local.pdf')
pdf.showPage();pdf.save()
