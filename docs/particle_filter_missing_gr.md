# Particle-filter handling of missing horizontal-well GR | تعامل مرشح الجسيمات مع قيم GR المفقودة في الآبار الأفقية

## Input policy | سياسة المدخلات

- The paired typewell must contain finite `TVT` and `GR` values, with strictly increasing `TVT`.
  يجب أن يحتوي البئر المرجعي المقترن على قيم منتهية عددياً لكل من `TVT` و`GR`، وأن تكون قيم `TVT` متزايدة بصرامة.
- Horizontal-well GR in the visible pre-PS calibration prefix must be finite.
  يجب أن تكون قيم GR في بادئة المعايرة المرئية قبل PS للبئر الأفقي منتهية عددياً.
- NaN values are permitted in the hidden/evaluation interval.
  يُسمح بقيم NaN في الجزء المخفي/جزء التقييم.
- Positive and negative infinity are rejected everywhere.
  تُرفض قيم اللانهاية الموجبة والسالبة في جميع المواضع.
- Original NaN rows remain NaN after trailing smoothing; previous samples are not copied forward into missing rows.
  تظل الصفوف الأصلية التي تحتوي على NaN مفقودة بعد التنعيم اللاحق؛ ولا تُنسخ قيم العينات السابقة إلى الصفوف المفقودة.
- A post-PS observation bin with at least one finite GR value uses the mean of its finite, causally smoothed observations.
  تستخدم نافذة الرصد بعد PS التي تحتوي على قيمة GR منتهية واحدة على الأقل متوسط مشاهداتها المنتهية بعد التنعيم السببي.
- A post-PS bin with no finite GR values performs no likelihood update; particles continue under the motion model. Predictions remain available, but uncertainty should be expected to increase.
  لا تنفذ نافذة ما بعد PS التي لا تحتوي على أي قيمة GR منتهية تحديثاً للاحتمالية؛ بل تواصل الجسيمات وفق نموذج الحركة. وتظل التنبؤات متاحة، لكن يُتوقع ازدياد عدم اليقين.

The horizontal GR smoother is trailing (causal): its value at row *t* depends only on rows at or before *t*. Missing rows are not filled from a global mean and are not allowed to create synthetic observations.

منعّم GR للبئر الأفقي لاحق وسببي؛ فقيمته عند الصف *t* تعتمد على الصفوف السابقة له أو عنده فقط. ولا تُملأ الصفوف المفقودة بمتوسط عام، ولا يُسمح لها بإنشاء مشاهدات اصطناعية.

## Evaluation protocol | بروتوكول التقييم

`examples/cv_pf.py` supports both legacy paired-well files and separated `inputs/` + `truth/` bundles. In the separated layout, `inputs/<well>__horizontal_well.csv` contains `GR` and `TVT_input`, `inputs/<well>__typewell.csv` contains the reference curve, and `truth/<well>__truth.csv` contains `row,true_tvt`. Truth row indices must exactly match the forecast interval. The visible prefix must remain complete because it is used for GR calibration. Only `TVT_input` and `GR` are passed to the predictor; truth remains separate for scoring.

يدعم `examples/cv_pf.py` كلاً من ملفات الآبار المقترنة بالتنسيق السابق وحزم البيانات المفصولة إلى `inputs/` و`truth/`. في البنية المفصولة، يحتوي `inputs/<well>__horizontal_well.csv` على `GR` و`TVT_input`، ويحتوي `inputs/<well>__typewell.csv` على المنحنى المرجعي، بينما يحتوي `truth/<well>__truth.csv` على `row,true_tvt`. يجب أن تتطابق فهارس صفوف الحقيقة تماماً مع فترة التنبؤ. ويجب أن تبقى البادئة المرئية مكتملة لأنها تُستخدم لمعايرة GR. لا يُمرر إلى المتنبئ سوى `TVT_input` و`GR`؛ وتظل الحقيقة منفصلة لاستخدامها في احتساب النتائج.

The outer and inner splits are grouped by well. This is a retrospective artificial-start experiment on synthetic training wells, not an official external holdout.

تُجمّع التقسيمات الخارجية والداخلية حسب البئر. وهذه تجربة استعادية ببداية اصطناعية على آبار تدريب اصطناعية، وليست مجموعة اختبار خارجية رسمية.

## Causality boundary | حدود السببية

- `smooth=False` returns forward-filter estimates. Its GR preprocessing is causal.
  يعيد `smooth=False` تقديرات المرشح الأمامي، وتكون المعالجة المسبقة لـ GR فيه سببية.
- `smooth=True` applies FFBSi fixed-interval smoothing and therefore uses observations later in the evaluation interval. It is retrospective and must not be described as an online/causal prediction.
  يطبق `smooth=True` تنعيم FFBSi على فترة ثابتة، ولذلك يستخدم مشاهدات لاحقة ضمن فترة التقييم. وهو أسلوب استعادي ولا يجوز وصفه بأنه تنبؤ آني أو سببي.

## Tests | الاختبارات

Run | التشغيل:

```bash
pytest -q tests/test_nan.py tests/test_cv_pf_missing_gr.py tests/test_cv_pf_gap_stats.py
```

Coverage includes scattered, contiguous, evaluation-start/evaluation-end, and all-missing evaluation GR; missing visible calibration GR; infinities; non-contiguous/infinite `TVT_input`; invariance of earlier forward predictions to changed future GR; missing-row preservation; and split-layout truth isolation and row alignment.

تشمل التغطية حالات GR المفقود المتناثر والمتصل، والمفقود عند بداية التقييم أو نهايته، والمفقود بالكامل خلال التقييم؛ كما تشمل GR المفقود في معايرة الجزء المرئي، وقيم اللانهاية، وقيم `TVT_input` غير المتصلة أو اللانهائية، وثبات التنبؤات الأمامية السابقة عند تغيير GR المستقبلي، والحفاظ على الصفوف المفقودة، وعزل الحقيقة ومحاذاة الصفوف في بنية البيانات المفصولة.

Passing unit tests establish behavior on the synthetic fixtures only. They do not establish real-well robustness or geological validity.

يثبت نجاح اختبارات الوحدة السلوك على بيانات الاختبار الاصطناعية فقط، ولا يثبت المتانة على الآبار الحقيقية أو الصلاحية الجيولوجية.
