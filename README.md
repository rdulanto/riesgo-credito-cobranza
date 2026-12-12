# Credit risk and collections priority

*[Español más abajo](#español)*

**With the same collections team, who should we call first?** A one-month default model on 30,000 credit card clients, turned into a call queue for a team that can only reach part of the portfolio.

**Project page, model card and limits:** [ricardodulanto.com/en/projects/credit-risk-collections](https://ricardodulanto.com/en/projects/credit-risk-collections/)

![Summary](resumen-en.png)

## Result

Calling 10% of the portfolio (600 of 6,000 test clients), ranking by **expected loss** (default probability × debt) covers **61%** of the money at risk, against **45%** when calling the most overdue clients first, the usual practice. Ranking by probability alone covers 43%: what changes the decision is combining probability and debt.

| Call order (600 of 6,000 test clients) | Money at risk covered | Defaulting clients reached |
| --- | --- | --- |
| Most overdue first (usual practice) | 45% | 30% |
| Largest debt first | 48% | 10% |
| Highest default probability | 43% | 32% |
| **Highest expected loss (probability × debt)** | **61%** | 22% |

The trade-off is stated, not hidden: the expected-loss queue reaches fewer defaulting clients and more of the money. If the goal is to contact as many defaulters as possible, ranking by probability is the better order. The same comparison at 5% and 20% capacity is in `resultados.json`.

| Model (test set, 6,000 clients) | AUC | KS | Brier |
| --- | --- | --- | --- |
| Rule: "overdue this month" | 0.68 | – | – |
| Logistic regression | 0.74 | 0.39 | 0.143 |
| **LightGBM** | **0.78** | **0.42** | **0.135** |

**How each metric is defined**

- **Money at risk:** sum of the latest bill (`BILL_AMT1`, negatives set to 0) of the test clients who actually defaulted the next month. **Covered** is the share of that sum belonging to the clients in the call queue.
- **Defaulting clients reached:** share of the 1,327 test defaulters who are in the call queue.
- **AUC:** probability that a random defaulter gets a higher score than a random non-defaulter (0.5 is chance).
- **KS:** largest gap between the cumulative score distributions of defaulters and non-defaulters.
- **Brier score:** mean squared error of the predicted probabilities (lower is better).

## What it does

- **Three approaches compared:** the "overdue this month" rule, logistic regression and LightGBM. LightGBM was tuned on a separate validation set (60/20/20 stratified split, seed 42).
- **Protected attributes excluded:** sex, age and marital status are not model inputs. Adding them back raises test AUC by only 0.0008, so leaving them out costs almost nothing.
- **Bias check by sex and age band:** with the cost-based cutoff below, the share of defaulters caught is 74.9% for men and 74.7% for women, and between 72.6% and 77.5% across age bands. False alarm rates range from 33.9% to 41.6% across age bands, higher for clients under 30 and over 50.
- **Cost-based cutoff:** the threshold is chosen on validation data assuming a missed default costs 3, 5 or 10 times a needless preventive action. At 5×, the model flags 46% of clients, catches 75% of defaulters, and its total error cost is 14% lower than the rule's.
- **Calibration by decile:** predicted and actual default rates stay within 4 points in every decile (top decile: 71% predicted vs. 70% actual), so the probabilities can be used to compute expected loss.

## Data

[Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), UCI Machine Learning Repository, CC BY 4.0. 30,000 credit card clients in Taiwan, 2005, with six months of payment history; 22.1% defaulted the next month. The data is not stored in this repository: `src/descargar.py` downloads it. Out-of-dictionary codes in education (345 rows) and marital status (54 rows) are grouped into "other", and every derived feature uses only months before the one being predicted.

## How to run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/descargar.py     # data/ccd.xls
python src/analisis.py      # resultados.json
python src/figuras.py en    # summary image (es or en; uses the Inter font if installed)
```

File names, variables and comments are in Spanish.

## Limits

- 2005 data from another country: the method transfers, the numbers do not.
- Money at risk uses the latest bill as a proxy for the debt.
- It does not measure whether calling changes the outcome. That needs an experiment with a control group.
- A random split, not a time split: the dataset has a single snapshot, so the result does not show how the model holds up over time.

Stack: Python, pandas, scikit-learn, LightGBM, matplotlib.

---

## Español

### Riesgo de crédito y prioridad de cobranza

**Con el mismo equipo de cobranza, ¿a quién conviene llamar primero?** Un modelo de impago a un mes sobre 30,000 clientes de tarjeta, convertido en una cola de llamadas para un equipo que solo alcanza a parte de la cartera.

**Página del proyecto, ficha del modelo y límites:** [ricardodulanto.com/proyectos/riesgo-credito-cobranza](https://ricardodulanto.com/proyectos/riesgo-credito-cobranza/)

**Resultado.** Llamando al 10% de la cartera (600 de 6,000 clientes de prueba), ordenar por **pérdida esperada** (probabilidad de impago × deuda) cubre el **61%** del monto en riesgo, frente al **45%** de llamar primero a los más atrasados. Ordenar solo por probabilidad cubre 43%: lo que cambia la decisión es combinar probabilidad y deuda. A cambio, esa cola llega al 22% de los clientes que caen en impago, frente al 30% de la regla habitual; si el objetivo fuera contactar a más personas en impago, convendría ordenar por probabilidad.

- **Monto en riesgo:** suma de la última facturación (`BILL_AMT1`, negativos en 0) de los clientes de prueba que sí cayeron en impago. **Cubierto** es la parte de esa suma que corresponde a los clientes de la cola.
- **Modelos (prueba):** regla "atrasado este mes" AUC 0.68, regresión logística 0.74, LightGBM 0.78 (KS 0.42, Brier 0.135).
- **Sin sexo, edad ni estado civil:** usarlos solo subiría el AUC en 0.0008. Con el corte elegido, la captura de impagos es 74.9% en hombres y 74.7% en mujeres, y entre 72.6% y 77.5% por grupo de edad.
- **Corte por costo del error:** si no anticipar un impago cuesta 5 veces más que una acción preventiva innecesaria, el modelo marca al 46% de clientes, captura el 75% de los impagos y su costo total es 14% menor que el de la regla.
- **Calibración:** la probabilidad del modelo y el impago real difieren en menos de 4 puntos en cada decil.

**Datos.** [Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), UCI, licencia CC BY 4.0. 30,000 clientes de tarjeta, Taiwán, 2005. `src/descargar.py` los baja.

**Cómo reproducirlo.** `pip install -r requirements.txt`, luego `python src/descargar.py`, `python src/analisis.py` y `python src/figuras.py es`.

**Límites.** Datos de 2005 y de otro país: el método se traslada, las cifras no. El monto en riesgo usa la última facturación como aproximación de la deuda. No mide si llamar cambia el resultado (haría falta un experimento con grupo de control). La partición es aleatoria, no temporal.

---

Ricardo Dulanto · [ricardodulanto.com](https://ricardodulanto.com) · [LinkedIn](https://www.linkedin.com/in/rdulanto/)
