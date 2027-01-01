# Baseline models | النماذج الأساسية

The baseline module provides three deterministic reference methods. All methods consume only test-available columns: `MD`, `Z`, and the observed prefix of `TVT_input`.

توفر وحدة النماذج الأساسية ثلاث طرق مرجعية حتمية. وتستخدم جميع الطرق الأعمدة المتاحة وقت الاختبار فقط: `MD` و`Z` والجزء المرصود من `TVT_input`.

## Methods | الطرق

- **last_tvt** — repeat the final observed TVT value.
  **last_tvt** — تكرار آخر قيمة مرصودة من TVT.
- **flat_top** — infer `TopZ = TVT_input + Z` at the final observed row and hold TopZ constant: `TVT_hat = TopZ_last - Z`.
  **flat_top** — استنتاج `TopZ = TVT_input + Z` عند آخر صف مرصود، ثم تثبيت قيمة TopZ: `TVT_hat = TopZ_last - Z`.
- **lin_top** — fit a least-squares line to `TopZ = TVT_input + Z` over the last K observed rows, then extrapolate against MD and subtract Z.
  **lin_top** — ملاءمة خط بطريقة المربعات الصغرى إلى `TopZ = TVT_input + Z` على آخر K صفوف مرصودة، ثم الاستقراء باستخدام MD وطرح Z.

Run | التشغيل:

```bash
python examples/baseline.py --data data/ --method lin_top --k 50 --out submission_baseline.csv
```

The geometric assumption is intentionally aligned with the synthetic generator. Performance on synthetic data therefore must not be interpreted as evidence of performance on real wells.

يتوافق الافتراض الهندسي عمداً مع طريقة بناء مولّد البيانات الاصطناعية. لذلك لا يجوز تفسير الأداء على البيانات الاصطناعية على أنه دليل على الأداء في الآبار الحقيقية.
