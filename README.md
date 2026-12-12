# Riesgo de crédito y prioridad de cobranza

Con el mismo equipo de cobranza, ¿a quién conviene llamar primero? / *With the same collections team, who should we call first?*

**Resultado:** llamando al 10% de la cartera, ordenar por pérdida esperada (probabilidad de impago × deuda) cubre el **61%** del monto en riesgo, frente al **45%** de llamar primero a los más atrasados. Ordenar solo por probabilidad cubre 43%: lo que cambia la decisión es combinar probabilidad y deuda.

Explicación completa, ficha del modelo y límites: [ricardodulanto.com/proyectos/riesgo-credito-cobranza](https://ricardodulanto.com/proyectos/riesgo-credito-cobranza/) · [English](https://ricardodulanto.com/en/projects/credit-risk-collections/)

## Qué hace

- Compara la regla "atrasado este mes", una regresión logística y LightGBM (AUC 0.68, 0.74 y 0.78 en prueba).
- Excluye sexo, edad y estado civil del modelo y revisa sesgo por sexo y edad.
- Elige el punto de corte por costo del error (3, 5 y 10 veces) y compara cuatro órdenes de cobranza con capacidad de 5%, 10% y 20%.
- Revisa calibración por decil.

## Datos

[Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), UCI Machine Learning Repository, licencia CC BY 4.0. 30,000 clientes de tarjeta, Taiwán, 2005. Los datos no se incluyen en el repositorio: `src/descargar.py` los baja.

## Cómo reproducirlo

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/descargar.py     # data/ccd.xls
python src/analisis.py      # resultados.json
python src/figuras.py es    # imagen del resumen (usa la fuente Inter si está instalada)
```

## Límites

Datos de 2005 y de otro país: el método se traslada, las cifras no. El monto en riesgo usa la última facturación como aproximación de la deuda. No mide si llamar cambia el resultado (haría falta un experimento con grupo de control).

Autor: Ricardo Dulanto · [ricardodulanto.com](https://ricardodulanto.com)
