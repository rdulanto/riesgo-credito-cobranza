"""Riesgo de crédito y priorización de cobranza sobre UCI Default of Credit Card Clients (CC BY 4.0)."""
import json
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, brier_score_loss, roc_curve
import lightgbm as lgb

SEED = 42
out = {}

d = pd.read_excel('data/ccd.xls', header=1)
d = d.rename(columns={'default payment next month': 'y', 'PAY_0': 'PAY_1'})
out['filas'] = len(d)
out['duplicados_id'] = int(d['ID'].duplicated().sum())
out['tasa_impago'] = round(d.y.mean(), 4)

# Limpieza documentada
cl = {}
cl['education_fuera_de_codigo'] = int((~d.EDUCATION.isin([1, 2, 3, 4])).sum())
d.loc[~d.EDUCATION.isin([1, 2, 3, 4]), 'EDUCATION'] = 4
cl['marriage_fuera_de_codigo'] = int((~d.MARRIAGE.isin([1, 2, 3])).sum())
d.loc[~d.MARRIAGE.isin([1, 2, 3]), 'MARRIAGE'] = 3
out['limpieza'] = cl

# Variables derivadas (todas anteriores al mes que se predice)
pay = [f'PAY_{i}' for i in range(1, 7)]
bill = [f'BILL_AMT{i}' for i in range(1, 7)]
pam = [f'PAY_AMT{i}' for i in range(1, 7)]
d['MESES_CON_ATRASO'] = (d[pay] > 0).sum(axis=1)
d['ATRASO_MAX'] = d[pay].max(axis=1)
d['USO_LINEA'] = d['BILL_AMT1'] / d['LIMIT_BAL']
d['PAGO_SOBRE_DEUDA'] = d['PAY_AMT1'] / d['BILL_AMT1'].clip(lower=1)
d['PAGO_SOBRE_DEUDA'] = d['PAGO_SOBRE_DEUDA'].clip(upper=5)

protegidas = ['SEX', 'MARRIAGE', 'AGE']
base = ['LIMIT_BAL', 'EDUCATION'] + pay + bill + pam + ['MESES_CON_ATRASO', 'ATRASO_MAX', 'USO_LINEA', 'PAGO_SOBRE_DEUDA']
X_all = base + protegidas

tr, te = train_test_split(d, test_size=0.2, stratify=d.y, random_state=SEED)
tr, va = train_test_split(tr, test_size=0.25, stratify=tr.y, random_state=SEED)
out['particion'] = {'entrenamiento': len(tr), 'validacion': len(va), 'prueba': len(te)}


def ks(y, p):
    f, t, _ = roc_curve(y, p)
    return float(np.max(t - f))


def metr(y, p):
    return {'auc': round(roc_auc_score(y, p), 4), 'ks': round(ks(y, p), 4), 'brier': round(brier_score_loss(y, p), 4)}


modelos = {}
# 1. Regla de negocio: atrasado este mes
regla_te = (te.PAY_1 >= 1).astype(float)
modelos['Regla: atrasado este mes'] = {
    'auc': round(roc_auc_score(te.y, regla_te), 4),
    'marcados_pct': round(regla_te.mean(), 4),
    'captura_impagos': round(regla_te[te.y == 1].mean(), 4),
    'precision': round(te.y[regla_te == 1].mean(), 4),
}

# 2. Regresión logística sin variables protegidas
lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=0.5))
lr.fit(tr[base], tr.y)
p_lr = lr.predict_proba(te[base])[:, 1]
modelos['Regresión logística'] = metr(te.y, p_lr)

# 3. LightGBM sin variables protegidas (ajuste simple en validación)
best = None
for nl in [8, 16, 31]:
    for lrate in [0.03, 0.05]:
        m = lgb.LGBMClassifier(n_estimators=2000, learning_rate=lrate, num_leaves=nl, min_child_samples=50,
                               subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=SEED, verbose=-1)
        m.fit(tr[base], tr.y, eval_set=[(va[base], va.y)], eval_metric='auc',
              callbacks=[lgb.early_stopping(100, verbose=False)])
        auc = roc_auc_score(va.y, m.predict_proba(va[base])[:, 1])
        if best is None or auc > best[0]:
            best = (auc, nl, lrate, m.best_iteration_, m)
out['lgbm_mejor'] = {'auc_validacion': round(best[0], 4), 'num_leaves': best[1], 'learning_rate': best[2], 'arboles': int(best[3])}
gbm = best[4]
p_gb = gbm.predict_proba(te[base])[:, 1]
p_gb_va = gbm.predict_proba(va[base])[:, 1]
modelos['LightGBM'] = metr(te.y, p_gb)

# 4. ¿Cuánto aporta usar sexo, edad y estado civil? (no se usa en producción)
gbp = lgb.LGBMClassifier(n_estimators=best[3], learning_rate=best[2], num_leaves=best[1], min_child_samples=50,
                         subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=SEED, verbose=-1)
gbp.fit(tr[X_all], tr.y)
out['aporte_protegidas_auc'] = round(roc_auc_score(te.y, gbp.predict_proba(te[X_all])[:, 1]) - modelos['LightGBM']['auc'], 4)
out['modelos'] = modelos

# Punto de corte por costo del error (acción preventiva sobre el cliente)
# Supuesto: no anticipar un impago cuesta R veces más que una acción preventiva innecesaria.
cortes = {}
for R in [3, 5, 10]:
    ths = np.linspace(0.02, 0.9, 89)
    costs = [((p_gb_va < t) & (va.y == 1)).sum() * R + ((p_gb_va >= t) & (va.y == 0)).sum() for t in ths]
    t = float(ths[int(np.argmin(costs))])
    flag = p_gb >= t
    cortes[R] = {
        'corte': round(t, 2),
        'marcados_pct': round(flag.mean(), 4),
        'captura_impagos': round(flag[te.y.values == 1].mean(), 4),
        'precision': round(te.y.values[flag].mean(), 4),
    }
    # costo frente a la regla
    cost_m = ((~flag) & (te.y.values == 1)).sum() * R + (flag & (te.y.values == 0)).sum()
    rf = regla_te.values == 1
    cost_r = ((~rf) & (te.y.values == 1)).sum() * R + (rf & (te.y.values == 0)).sum()
    cortes[R]['costo_modelo'] = int(cost_m)
    cortes[R]['costo_regla'] = int(cost_r)
    cortes[R]['ahorro_vs_regla_pct'] = round(1 - cost_m / cost_r, 4)
out['cortes'] = cortes

# Revisión de sesgos con el corte R=5
t5 = cortes[5]['corte']
te = te.assign(p=p_gb, flag=(p_gb >= t5))
te['edad_grupo'] = pd.cut(te.AGE, [0, 29, 39, 49, 100], labels=['21-29', '30-39', '40-49', '50+'])
te['sexo'] = te.SEX.map({1: 'Hombre', 2: 'Mujer'})
sesgo = {}
for g in ['sexo', 'edad_grupo']:
    rows = []
    for k, s in te.groupby(g, observed=True):
        rows.append({
            'grupo': str(k), 'n': int(len(s)), 'tasa_impago': round(s.y.mean(), 4),
            'marcados_pct': round(s.flag.mean(), 4),
            'captura_impagos': round(s.flag[s.y == 1].mean(), 4),
            'falsas_alarmas_pct': round(s.flag[s.y == 0].mean(), 4),
            'auc': round(roc_auc_score(s.y, s.p), 4),
        })
    sesgo[g] = rows
out['sesgo'] = sesgo

# Calibración por decil
te['decil'] = pd.qcut(te.p, 10, labels=False)
out['calibracion'] = [{'decil': int(k) + 1, 'prob_media': round(s.p.mean(), 4), 'impago_real': round(s.y.mean(), 4)}
                      for k, s in te.groupby('decil')]

# Importancia (ganancia)
imp = pd.Series(gbm.booster_.feature_importance('gain'), index=base).sort_values(ascending=False)
out['importancia_top8'] = [{'variable': k, 'peso_pct': round(v / imp.sum(), 4)} for k, v in imp.head(8).items()]

# Parte 2: cobranza con capacidad limitada
te['exposicion'] = te.BILL_AMT1.clip(lower=0)
imp_total = int(te.y.sum())
monto_total = float(te.loc[te.y == 1, 'exposicion'].sum())
cob = {}
for cap in [0.05, 0.10, 0.20]:
    n = int(len(te) * cap)
    estr = {
        'Más atrasados primero': te.sort_values(['ATRASO_MAX', 'PAY_1', 'exposicion'], ascending=False),
        'Mayor deuda primero': te.sort_values('exposicion', ascending=False),
        'Mayor probabilidad de impago': te.sort_values('p', ascending=False),
        'Mayor pérdida esperada (prob. x deuda)': te.assign(pe=te.p * te.exposicion).sort_values('pe', ascending=False),
    }
    res = {}
    for k, s in estr.items():
        top = s.head(n)
        res[k] = {'impagos_contactados_pct': round(top.y.sum() / imp_total, 4),
                  'monto_en_riesgo_cubierto_pct': round(top.loc[top.y == 1, 'exposicion'].sum() / monto_total, 4)}
    cob[f'{int(cap*100)}%'] = {'clientes_a_contactar': n, 'estrategias': res}
out['cobranza'] = {'clientes_prueba': len(te), 'impagos_prueba': imp_total, 'capacidades': cob}

json.dump(out, open('resultados.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
