# Spatial dip transfer | نقل الميل مكانياً بين الآبار

## Model | النموذج

The spatial-dip baseline estimates the local slope of `TopZ = TVT + Z` against MD for each training well. It transfers an inverse-distance-weighted mean of those slopes to a held-out well, anchored at the final observed `TVT_input + Z` value. Only training-well `TVT` is used to estimate neighbor slopes; held-out post-PS truth is not an input.

يقدّر نموذج الميل المكاني ميل `TopZ = TVT + Z` بالنسبة إلى MD لكل بئر تدريبي. ثم ينقل المتوسط المرجح عكسياً بالمسافة لهذه الميول إلى البئر المحجوز، مع تثبيت التنبؤ عند آخر قيمة مرصودة من `TVT_input + Z`. تُستخدم قيم `TVT` لآبار التدريب فقط لتقدير ميول الجيران، ولا تدخل حقيقة ما بعد PS للبئر المحجوز ضمن المدخلات.

## Synthetic spatial generator | مولّد البيانات المكانية الاصطناعية

`examples/generate_spatial_synthetic.py` creates multiple wells on a spatial grid with a smooth regional dip field and small well-specific residuals. Predictor inputs and post-PS truth are written separately. The generator is synthetic and is not calibrated to a real field.

ينشئ `examples/generate_spatial_synthetic.py` عدة آبار على شبكة مكانية مع حقل ميل إقليمي ناعم وانحرافات صغيرة خاصة بكل بئر. وتُحفظ مدخلات التنبؤ وحقيقة ما بعد PS في ملفات منفصلة. المولّد اصطناعي وغير معاير على حقل حقيقي.

## Validation | التحقق

Run leave-one-well-out validation:

تشغيل تحقق ترك بئر واحد خارج التدريب في كل مرة:

```bash
python examples/cv_spatial_dip.py --n-wells 16 --rows 500 --seed 2027 --out spatial_cv_results.csv
```

For each fold, all other wells are training neighbors. Both `lin_top` and spatial dip predictions are created before the held-out truth is read for scoring. Report the per-well RMSE, macro-average RMSE, and spatial win rate. This is a controlled synthetic proof-of-function, not evidence of geological validity or real-well performance.

في كل طية، تكون جميع الآبار الأخرى جيراناً تدريبيين. تُنشأ تنبؤات `lin_top` والميل المكاني قبل قراءة حقيقة البئر المحجوز لأغراض التقييم. تُسجّل RMSE لكل بئر ومتوسط RMSE بين الآبار ومعدل تفوق النموذج المكاني. وهذا اختبار وظيفي مضبوط على بيانات اصطناعية، وليس دليلاً على الصلاحية الجيولوجية أو الأداء على آبار حقيقية.

## Limitations | القيود

The model assumes local dip is spatially smooth and that wellhead distance is a useful proxy for geological similarity. It does not model faults, stratigraphic discontinuities, anisotropy, structural boundaries, or uncertainty. Do not use it as a field predictor without lawful real-data validation and spatially blocked evaluation.

يفترض النموذج أن الميل المحلي يتغير مكانياً بسلاسة، وأن المسافة بين بدايات الآبار مؤشر مناسب للتشابه الجيولوجي. ولا يمثل الفوالق أو الانقطاعات الطباقية أو تفاوت الاتجاهات أو الحدود التركيبية أو عدم اليقين. لا تستخدمه للتنبؤ الميداني قبل التحقق القانوني ببيانات حقيقية وإجراء تقييم مكاني محجوب.
