import json, sys, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import os
for f in ['/usr/share/fonts/opentype/inter/Inter-Regular.otf','/usr/share/fonts/opentype/inter/Inter-Bold.otf']:
    if os.path.exists(f): font_manager.fontManager.addfont(f)
plt.rcParams.update({'font.family':['Inter','DejaVu Sans']})
lang=sys.argv[1] if len(sys.argv)>1 else 'es'
r=json.load(open('resultados.json'))
BG='#FAFAF8'; INK='#16181D'; MUT='#5F646B'; ACC='#0F5C6B'; GRY='#B9BDC2'; LINE='#E8E8E6'
T={'es':dict(
 h='¿A quién llamar primero en cobranza?',
 sub='Riesgo de impago a un mes y priorización con capacidad limitada. Fuente: UCI, Default of Credit Card Clients (30,000 clientes, Taiwán, 2005).',
 k=[('Capacidad de ordenar (AUC)','0.78 vs. 0.68','modelo vs. regla "atrasado este mes"'),('Monto en riesgo cubierto','61% vs. 45%','llamando al 10% de la cartera'),('Costo del error vs. la regla','−14%','si no anticipar un impago cuesta 5 veces más')],
 h1='1. Con el mismo equipo, ¿qué orden recupera más?',
 s1='Porcentaje del monto en riesgo (deuda de quienes sí cayeron en impago) que se cubre al llamar al 10% de los clientes.',
 lab=['Pérdida esperada (prob. × deuda)','Mayor deuda primero','Más atrasados primero (habitual)','Mayor probabilidad de impago'],
 h2='2. ¿Las probabilidades son creíbles?',
 s2='Probabilidad promedio del modelo vs. impago real, por decil de riesgo (6,000 clientes de prueba).',
 l1='Probabilidad del modelo', l2='Impago real', x='Decil de riesgo (1 = menor)'),
'en':dict(
 h='Who should collections call first?',
 sub='One-month default risk and prioritization with limited capacity. Source: UCI, Default of Credit Card Clients (30,000 clients, Taiwan, 2005).',
 k=[('Ranking power (AUC)','0.78 vs. 0.68','model vs. "late this month" rule'),('Money at risk covered','61% vs. 45%','calling 10% of the portfolio'),('Cost of errors vs. the rule','−14%','if a missed default costs 5x more')],
 h1='1. Same team: which order recovers more?',
 s1='Share of money at risk (debt of clients who did default) covered by calling 10% of clients.',
 lab=['Expected loss (prob. × debt)','Largest debt first','Most overdue first (usual)','Highest default probability'],
 h2='2. Are the probabilities believable?',
 s2='Average model probability vs. actual default, by risk decile (6,000 test clients).',
 l1='Model probability', l2='Actual default', x='Risk decile (1 = lowest)')}[lang]
order=['Mayor pérdida esperada (prob. x deuda)','Mayor deuda primero','Más atrasados primero','Mayor probabilidad de impago']
est=r['cobranza']['capacidades']['10%']['estrategias']
vals=[est[k]['monto_en_riesgo_cubierto_pct']*100 for k in order][::-1]
labs=T['lab'][::-1]; cols=[GRY,GRY,GRY,ACC]
fig=plt.figure(figsize=(9.6,7.6),dpi=200,facecolor=BG)
def t(x,y,s,**k): fig.text(x,y,s,color=k.pop('c',INK),**k)
t(.05,.94,T['h'],size=21,weight='bold'); t(.05,.905,T['sub'],size=8,c=MUT)
for i,(a,b,c) in enumerate(T['k']):
    x=.05+i*.31; t(x,.845,a,size=9.5); t(x,.79,b,size=24,c=ACC); t(x,.755,c,size=8,c=MUT)
t(.05,.68,T['h1'],size=15,weight='bold'); t(.05,.65,T['s1'],size=8,c=MUT)
ax=fig.add_axes([.32,.40,.60,.22],facecolor='white')
ax.barh(labs,vals,color=cols,height=.6)
for i,v in enumerate(vals): ax.text(v+1,i,f'{v:.0f}%',va='center',size=10,color=INK)
ax.set_xlim(0,80); ax.tick_params(axis='y',labelsize=9.5,colors=INK,length=0); ax.tick_params(axis='x',labelsize=8,colors=MUT,length=0)
for s in ax.spines.values(): s.set_visible(False)
ax.xaxis.grid(True,color=LINE); ax.set_axisbelow(True); ax.set_xticks([0,20,40,60,80]); ax.set_xticklabels(['0%','20%','40%','60%','80%'])
t(.05,.335,T['h2'],size=15,weight='bold'); t(.05,.305,T['s2'],size=8,c=MUT)
ax2=fig.add_axes([.08,.07,.84,.21],facecolor='white')
cal=r['calibracion']; d=[c['decil'] for c in cal]
ax2.plot(d,[c['prob_media']*100 for c in cal],color=GRY,lw=2,marker='o',label=T['l1'])
ax2.plot(d,[c['impago_real']*100 for c in cal],color=ACC,lw=2.5,marker='o',label=T['l2'])
ax2.set_xticks(d); ax2.set_xlabel(T['x'],size=8.5,color=MUT)
ax2.set_yticks([0,20,40,60,80]); ax2.set_yticklabels(['0%','20%','40%','60%','80%']); ax2.tick_params(labelsize=8,colors=MUT,length=0)
for s in ax2.spines.values(): s.set_visible(False)
ax2.yaxis.grid(True,color=LINE); ax2.set_axisbelow(True); ax2.legend(frameon=False,fontsize=8.5,loc='upper left')
suf='' if lang=='es' else '-en'
fig.savefig(f'resumen{suf}.png',facecolor=BG)
if lang=='es':
    f2=plt.figure(figsize=(6,2.275),dpi=200,facecolor=BG)
    a=f2.add_axes([.40,.12,.54,.76],facecolor=BG)
    a.barh(labs,vals,color=cols,height=.62)
    for i,v in enumerate(vals): a.text(v+1,i,f'{v:.0f}%',va='center',size=10,color=INK)
    a.set_xlim(0,75); a.set_xticks([]); a.tick_params(axis='y',labelsize=9,colors=INK,length=0)
    for s in a.spines.values(): s.set_visible(False)
    f2.savefig('miniatura.png',facecolor=BG)
