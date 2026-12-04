from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = Path(__file__).resolve().parent
VIS = ROOT / 'visuals'
VIS.mkdir(exist_ok=True)
rng = np.random.default_rng(41)
n = 5000
start = pd.Timestamp('2024-01-01')
days = rng.integers(0, 730, n)
admit = start + pd.to_timedelta(days, unit='D')
depts = np.array(['Emergency','Cardiology','Orthopedics','General Medicine','Neurology','Oncology','Maternity','Pediatrics'])
weights = [0.28,0.12,0.13,0.18,0.08,0.07,0.07,0.07]
department = rng.choice(depts, n, p=weights)
sex = rng.choice(['Female','Male','Other / Unknown'], n, p=[.51,.475,.015])
age = np.clip(np.rint(rng.normal(51, 23, n)), 0, 98).astype(int)
ptype = rng.choice(['Emergency','Urgent','Elective'], n, p=[.46,.22,.32])
weekend = pd.Series(admit).dt.day_of_week.to_numpy() >= 5
wait = np.clip(rng.gamma(2.2, 37, n) + np.where(ptype=='Emergency', 0, 28) + weekend*9, 3, 480).round().astype(int)
base_los = np.select([department=='Oncology', department=='Orthopedics', department=='Cardiology', department=='Maternity', department=='Pediatrics'], [6.2,4.3,4.1,2.1,2.8], default=3.5)
los = np.clip(np.rint(rng.gamma(2.1, base_los/2.1, n)), 1, 30).astype(int)
# A small share of visits have longer stays, as seen in operational data.
los += (rng.random(n) < .07) * rng.integers(3, 9, n)
los = los.astype(int)
discharge = admit + pd.to_timedelta(los, unit='D')
capacity = {'Emergency':78,'Cardiology':44,'Orthopedics':51,'General Medicine':68,'Neurology':36,'Oncology':32,'Maternity':40,'Pediatrics':38}
occupancy = np.clip(rng.normal([capacity[d] for d in department], 11), 42, 99).round(1)
base_cost = {'Emergency':1350,'Cardiology':4600,'Orthopedics':3900,'General Medicine':2900,'Neurology':4200,'Oncology':5900,'Maternity':2500,'Pediatrics':2100}
charge = np.array([base_cost[d] for d in department]) + los*rng.normal(680,105,n) + age*9 + rng.normal(0,700,n)
charge = np.maximum(charge, 450).round(2)
readmit_prob = np.clip(.055 + (age>65)*.08 + (los>7)*.08 + np.isin(department,['Cardiology','Oncology'])*.035, .02, .42)
readmit = rng.random(n) < readmit_prob
outcomes = rng.choice(['Home','Transfer','Expired'], n, p=[.91,.075,.015])
# Keep mortality uncommon and concentrated in older patients and longer stays.
expired_prob = np.clip(.004 + (age>75)*.025 + (los>10)*.02, .002, .12)
outcomes = np.where(rng.random(n)<expired_prob, 'Expired', outcomes)
df = pd.DataFrame({
    'admission_id':[f'ADM-{i:06d}' for i in range(1,n+1)],
    'patient_id':[f'PAT-{x:06d}' for x in rng.integers(1, 3601, n)],
    'admission_date':admit.strftime('%Y-%m-%d'),
    'discharge_date':discharge.strftime('%Y-%m-%d'),
    'department':department,
    'admission_type':ptype,
    'age':age,
    'sex':sex,
    'wait_minutes':wait,
    'length_of_stay_days':los,
    'estimated_cost_usd':charge,
    'occupancy_pct':occupancy,
    'readmitted_30d':readmit.astype(int),
    'discharge_disposition':outcomes
})
df.to_csv(ROOT/'hospital_admissions.csv', index=False)
# Monthly operations page
DARK='#101923'; PANEL='#182632'; GRID='#2a3b48'; TEXT='#e7edf1'; MUTED='#9aabb7'; TEAL='#46c2aa'; BLUE='#6ca6dd'; AMBER='#e9b66b'; RED='#df7777'
plt.rcParams.update({'font.family':'DejaVu Sans','axes.edgecolor':GRID,'axes.labelcolor':MUTED,'xtick.color':MUTED,'ytick.color':MUTED,'text.color':TEXT,'figure.facecolor':DARK,'axes.facecolor':PANEL})
monthly=df.assign(month=pd.to_datetime(df.admission_date).dt.to_period('M').dt.to_timestamp()).groupby('month').agg(admissions=('admission_id','count'),wait=('wait_minutes','mean'),cost=('estimated_cost_usd','mean'),los=('length_of_stay_days','mean'))
fig=plt.figure(figsize=(16,9),facecolor=DARK)
gs=fig.add_gridspec(3,4,left=.055,right=.97,top=.66,bottom=.12,hspace=.58,wspace=.7)
fig.text(.055,.93,'HOSPITAL OPERATIONS',fontsize=10,color=TEAL,weight='bold')
fig.text(.055,.875,'Admissions, flow & cost',fontsize=25,weight='bold')
fig.text(.97,.93,'OPERATIONS REVIEW  |  JAN 2024 — DEC 2025',ha='right',fontsize=9,color=MUTED)
# KPI cards
kpis=[('ADMISSIONS',f'{len(df):,}',f'{monthly.admissions.mean():,.0f} average per month'),('AVG WAIT',f'{df.wait_minutes.mean():.0f} min',f'{(df.wait_minutes<=60).mean():.0%} seen within 60 min'),('AVG LENGTH OF STAY',f'{df.length_of_stay_days.mean():.1f} days',f'{(df.length_of_stay_days>7).mean():.1%} stays over 7 days'),('EST. COST',f'${df.estimated_cost_usd.mean():,.0f}',f'${df.estimated_cost_usd.sum()/1e6:.1f}m total modeled')]
for i,(label,val,sub) in enumerate(kpis):
    x=.055+i*.233
    fig.patches.append(plt.Rectangle((x,.73),.215,.105,transform=fig.transFigure,color=PANEL,ec=GRID,lw=.8))
    fig.text(x+.013,.803,label,fontsize=8,color=MUTED,weight='bold')
    fig.text(x+.013,.765,val,fontsize=20,weight='bold')
    fig.text(x+.013,.741,sub,fontsize=8,color=MUTED)
ax=fig.add_subplot(gs[0:2,0:3]); ax2=ax.twinx()
ax.plot(monthly.index,monthly.admissions,color=TEAL,lw=2.5,marker='o',ms=3)
ax2.plot(monthly.index,monthly.wait,color=AMBER,lw=1.8,alpha=.9)
ax.set_title('Monthly admission volume and average wait',loc='left',fontsize=11,weight='bold',pad=12)
ax.set_ylabel('Admissions'); ax2.set_ylabel('Wait (minutes)',color=AMBER); ax2.tick_params(axis='y',colors=AMBER)
ax.grid(axis='y',color=GRID,lw=.7); ax.spines[['top','right']].set_visible(False); ax2.spines[['top']].set_visible(False)
ax.set_xlim(monthly.index.min(), monthly.index.max()); ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3)); ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %y'))
ax.legend(['Admissions'],loc='upper left',frameon=False); ax2.legend(['Avg wait'],loc='upper right',frameon=False)
ax=fig.add_subplot(gs[0:2,3]); bydept=df.groupby('department').agg(count=('admission_id','size'),wait=('wait_minutes','mean')).sort_values('count')
ax.barh(bydept.index,bydept['count'],color=[TEAL if i==len(bydept)-1 else BLUE for i in range(len(bydept))],height=.64)
ax.set_title('Admissions by department',loc='left',fontsize=11,weight='bold',pad=12); ax.grid(axis='x',color=GRID,lw=.7); ax.spines[['top','right','left']].set_visible(False); ax.tick_params(axis='y',labelsize=8)
for y,v in enumerate(bydept['count']): ax.text(v+8,y,f'{v:,}',va='center',fontsize=8,color=TEXT)
ax=fig.add_subplot(gs[2,0:2]); q=df.assign(wait_band=pd.cut(df.wait_minutes,[0,30,60,120,240,500],labels=['≤30','31–60','61–120','121–240','>240'])).groupby(['department','wait_band'],observed=False).size().unstack(fill_value=0)
q=q.div(q.sum(axis=1),axis=0); left=np.zeros(len(q))
for band,color in zip(q.columns,[TEAL,BLUE,AMBER,'#d58c67',RED]):
    ax.barh(q.index,q[band],left=left,color=color,label=str(band),height=.65); left+=q[band].to_numpy()
ax.set_title('Wait time mix by department',loc='left',fontsize=11,weight='bold',pad=10); ax.set_xlim(0,1); ax.set_xticks([0,.25,.5,.75,1],['0%','25%','50%','75%','100%']); ax.legend(title='Minutes',ncol=5,frameon=False,fontsize=7,loc='lower center',bbox_to_anchor=(.5,-.45)); ax.spines[['top','right','left']].set_visible(False); ax.tick_params(axis='y',labelsize=8); ax.grid(axis='x',color=GRID,lw=.5)
ax=fig.add_subplot(gs[2,2:4]); sc=df.groupby('department').agg(wait=('wait_minutes','mean'),cost=('estimated_cost_usd','mean'),volume=('admission_id','size'))
for name,row in sc.iterrows(): ax.scatter(row.wait,row.cost,s=row.volume*.11,c=TEAL if name=='Emergency' else BLUE,alpha=.85,edgecolors=DARK,lw=1); ax.annotate(name,(row.wait,row.cost),xytext=(5,4),textcoords='offset points',fontsize=7,color=TEXT)
ax.set_title('Average wait vs modeled cost',loc='left',fontsize=11,weight='bold',pad=10); ax.set_xlabel('Average wait (minutes)'); ax.set_ylabel('Average estimated cost ($)'); ax.grid(color=GRID,lw=.6); ax.spines[['top','right']].set_visible(False)
fig.text(.055,.008,'Synthetic encounter-level data for portfolio demonstration  •  Costs are modeled estimates, not billed amounts',fontsize=8,color=MUTED)
fig.savefig(VIS/'hospital_operations_overview.png',dpi=180,facecolor=DARK,bbox_inches='tight'); plt.close(fig)
# Executive insight page by department
fig,axs=plt.subplots(1,3,figsize=(16,6),facecolor=DARK); fig.subplots_adjust(left=.08,right=.97,top=.78,bottom=.2,wspace=.36)
fig.text(.08,.92,'SERVICE LINE DETAIL',fontsize=10,color=TEAL,weight='bold'); fig.text(.08,.85,'Where the operating pressure sits',fontsize=23,weight='bold')
d=df.groupby('department').agg(admissions=('admission_id','size'),wait=('wait_minutes','mean'),los=('length_of_stay_days','mean'),cost=('estimated_cost_usd','mean'),readmit=('readmitted_30d','mean')).sort_values('admissions',ascending=False)
for ax,(metric,title,color) in zip(axs,[('wait','Average wait',AMBER),('los','Average stay',BLUE),('cost','Average estimated cost',TEAL)]):
    s=d.sort_values(metric); ax.barh(s.index,s[metric],color=color,height=.65); ax.set_title(title,loc='left',fontsize=12,weight='bold',pad=12); ax.grid(axis='x',color=GRID,lw=.6); ax.spines[['top','right','left']].set_visible(False); ax.tick_params(axis='y',labelsize=8)
    for y,v in enumerate(s[metric]): ax.text(v+max(s[metric])*.02,y,f'{v:.0f}' if metric!='cost' else f'${v:,.0f}',va='center',fontsize=8,color=TEXT)
fig.text(.08,.08,'Use the department slicer in Power BI to compare volume, flow, stay and cost together.',fontsize=9,color=MUTED)
fig.savefig(VIS/'department_pressure.png',dpi=180,facecolor=DARK,bbox_inches='tight'); plt.close(fig)
# Data quality / distribution page useful for dashboard drill-through
fig,axs=plt.subplots(2,2,figsize=(13,8),facecolor=DARK); fig.subplots_adjust(left=.09,right=.97,top=.82,bottom=.1,hspace=.5,wspace=.32)
fig.text(.09,.93,'PATIENT FLOW',fontsize=10,color=TEAL,weight='bold'); fig.text(.09,.86,'A closer look at throughput',fontsize=22,weight='bold')
ax=axs[0,0]; ax.hist(df.wait_minutes,bins=np.arange(0,501,20),color=TEAL,alpha=.9); ax.axvline(60,color=AMBER,ls='--',lw=1.5); ax.set_title('Wait time distribution',loc='left',weight='bold'); ax.set_xlabel('Minutes'); ax.set_ylabel('Admissions'); ax.grid(axis='y',color=GRID,lw=.5); ax.spines[['top','right']].set_visible(False)
ax=axs[0,1]; a=df.groupby('admission_type').agg(wait=('wait_minutes','mean'),n=('admission_id','size')).sort_values('wait'); ax.bar(a.index,a.wait,color=[BLUE,TEAL,AMBER]); ax.set_title('Average wait by admission type',loc='left',weight='bold'); ax.set_ylabel('Minutes'); ax.grid(axis='y',color=GRID,lw=.5); ax.spines[['top','right']].set_visible(False)
ax=axs[1,0]; arr=pd.crosstab(pd.to_datetime(df.admission_date).dt.day_name(),df.department).reindex(['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']); im=ax.imshow(arr.T,cmap='viridis',aspect='auto'); ax.set_yticks(range(len(arr.columns)),arr.columns,fontsize=7); ax.set_xticks(range(7),['Mon','Tue','Wed','Thu','Fri','Sat','Sun']); ax.set_title('Admissions by weekday and department',loc='left',weight='bold'); fig.colorbar(im,ax=ax,fraction=.04,pad=.03,label='Admissions')
ax=axs[1,1]; b=df.groupby('department').agg(readmit=('readmitted_30d','mean')).sort_values('readmit'); ax.barh(b.index,b.readmit*100,color=BLUE); ax.set_title('30-day readmission flag by department',loc='left',weight='bold'); ax.set_xlabel('Share of admissions (%)'); ax.grid(axis='x',color=GRID,lw=.5); ax.spines[['top','right','left']].set_visible(False); ax.tick_params(axis='y',labelsize=8)
fig.savefig(VIS/'patient_flow_detail.png',dpi=180,facecolor=DARK,bbox_inches='tight'); plt.close(fig)
print(f'Created {len(df)} admissions and 3 visuals in {ROOT}')


