# Spatial dip transfer | نقل الميل مكانياً بين الآبار

## Model | النموذج

The spatial-dip baseline estimates the local slope of `TopZ = TVT + Z` against MD for each training well. It transfers an inverse-distance-weighted mean of those slopes to a held-out well, anchored at the final observed `TVT_input + Z` value. Only training-well `TVT` is used to estimate neighbor slopes; held-out post-PS truth is not an input.

يقدّر نموذج الميل المكاني ميل `TopZ = TVT + Z` بالنسبة إلى MD لكل بئر تدريبي. ثم ينقل المتوسط المرجح عكسياً بالمسافة لهذه الميول إلى البئر المحجوز، مع تثبيت التنبؤ عند آخر قيمة مرصودة من `TVT_input + Z`. تُستخدم قيم `TVT` لآبار التدريب فقط لتقدير ميول الجيران، ولا تدخل حقيقة ما بعد PS للبئر المحجوز ضمن المدخلات.

## Synthetic spatial generator | مولّد البيانات المكانية الاصطناعية

`examples/generate_spatial_synthetic.py` defaults to a nonlinear regional field (`sin/cos` in wellhead X/Y), with configurable well-level slope noise and along-well undulation. A linear field remains available as a diagnostic. Predictor inputs and post-PS truth are written separately. The generator is synthetic and is not calibrated to a real field.

يستخدم `examples/generate_spatial_synthetic.py` افتراضياً حقلاً إقليمياً غير خطي (دوال `sin/cos` في إحداثيات بداية البئر)، مع إمكانية ضبط ضوضاء الميل الخاصة بالبئر وتموج المسار. ويظل الحقل الخطي متاحاً كاختبار تشخيصي. تُحفظ مدخلات التنبؤ وحقيقة ما بعد PS منفصلة. المولّد اصطناعي وغير معاير على حقل حقيقي.


## Validation | التحقق

Run leave-one-well-out validation:

تشغيل تحقق ترك بئر واحد خارج التدريب في كل مرة:

```bash
python examples/cv_spatial_dip.py --n-wells 16 --rows 500 --seed 2027 --k 100 --field-mode nonlinear --well-slope-noise 0.0015 --out spatial_cv_results.csv
python examples/cv_spatial_dip.py --n-wells 16 --rows 500 --seed 2027 --k 100 --field-mode nonlinear --well-slope-noise 0 --undulation-amplitude 0 --out spatial_cv_no_noise.csv
```

For each fold, all other wells are training neighbors. Both `lin_top` and spatial dip use the same trailing-window length `k`; both predictions are created before held-out truth is read for scoring. The second command removes well-slope noise and along-well undulation to test whether spatial transfer adds information beyond a denoising benefit. Compare per-well RMSE, macro-average RMSE, and spatial win rate across both runs. Do not interpret an improvement on one synthetic field as geological evidence; include the no-noise control and additional spatial holdouts before making that claim.

في كل طية، تكون جميع الآبار الأخرى جيراناً تدريبيين. يستخدم `lin_top` والنموذج المكاني طول النافذة نفسه `k`؛ ويُنشأ التنبؤان قبل قراءة حقيقة البئر المحجوز. يزيل الأمر الثاني ضوضاء ميل البئر وتموج المسار لاختبار ما إذا كان النقل المكاني يضيف معلومات تتجاوز أثر تقليل الضوضاء. قارن RMSE لكل بئر ومتوسط RMSE ومعدل التفوق بين التشغيلين. لا تفسر تحسناً على حقل اصطناعي واحد كدليل جيولوجي؛ أدرج اختبار عدم الضوضاء وتقسيمات مكانية إضافية قبل هذا الاستنتاج.

في كل طية، تكون جميع الآبار الأخرى جيراناً تدريبيين. تُنشأ تنبؤات `lin_top` والميل المكاني قبل قراءة حقيقة البئر المحجوز لأغراض التقييم. تُسجّل RMSE لكل بئر ومتوسط RMSE بين الآبار ومعدل تفوق النموذج المكاني. وهذا اختبار وظيفي مضبوط على بيانات اصطناعية، وليس دليلاً على الصلاحية الجيولوجية أو الأداء على آبار حقيقية.

## Observed synthetic results | النتائج الاصطناعية المرصودة

The full 16-well, 500-row LOOW run (seed 2027, `k=100`) on CI commit `79701b3` reported:

| Scenario | `lin_top` macro RMSE | Spatial macro RMSE | Spatial win rate |
|---|---:|---:|---:|
| Nonlinear field, slope noise 0.0015, undulation 2.0 | 1.8915167 | 2.2214749 | 37.5% |
| Nonlinear field, zero slope noise, zero undulation | approximately 0 | 1.2419920 | 0% |

The spatial model did not outperform the local baseline in either scenario. In the clean control, `lin_top` was effectively exact while spatial interpolation introduced error. These results do not support a claim of spatial predictive gain. Reproduce them with the two commands above; CI log: [run 53211639859](https://github.com/alqayadhia123/rogii-geosteering-ai/actions/runs/53211639859).

أظهر تشغيل LOOW الكامل على 16 بئراً و500 صف (البذرة 2027 و`k=100`) في commit `79701b3` النتائج التالية:

| السيناريو | متوسط RMSE لـ `lin_top` | متوسط RMSE المكاني | معدل تفوق المكاني |
|---|---:|---:|---:|
| حقل غير خطي، ضوضاء ميل 0.0015، تموج 2.0 | 1.8915167 | 2.2214749 | 37.5% |
| حقل غير خطي، بلا ضوضاء ميل وبلا تموج | يقارب الصفر | 1.2419920 | 0% |

لم يتفوق النموذج المكاني على النموذج المحلي في أي من السيناريوهين. وفي الحالة النظيفة، كان `lin_top` دقيقاً عملياً، بينما أدخل الاستيفاء المكاني خطأً. لا تدعم هذه النتائج ادعاء وجود مكسب تنبؤي مكاني. يمكن إعادة إنتاجها بالأمرين أعلاه؛ وسجل CI: [التشغيل 53211639859](https://github.com/alqayadhia123/rogii-geosteering-ai/actions/runs/53211639859).

## Limitations | القيود

The model assumes local dip is spatially smooth and that wellhead distance is a useful proxy for geological similarity. It does not model faults, stratigraphic discontinuities, anisotropy, structural boundaries, or uncertainty. The synthetic generator's regional field and noise are explicit assumptions, not a calibrated geological process. Do not use it as a field predictor without lawful real-data validation and spatially blocked evaluation.

يفترض النموذج أن الميل المحلي يتغير مكانياً بسلاسة، وأن المسافة بين بدايات الآبار مؤشر مناسب للتشابه الجيولوجي. ولا يمثل الفوالق أو الانقطاعات الطباقية أو تفاوت الاتجاهات أو الحدود التركيبية أو عدم اليقين. الحقل الإقليمي والضوضاء في المولّد افتراضات صريحة وليست عملية جيولوجية معايرة. لا تستخدمه للتنبؤ الميداني قبل التحقق القانوني ببيانات حقيقية وإجراء تقييم مكاني محجوب.

يفترض النموذج أن الميل المحلي يتغير مكانياً بسلاسة، وأن المسافة بين بدايات الآبار مؤشر مناسب للتشابه الجيولوجي. ولا يمثل الفوالق أو الانقطاعات الطباقية أو تفاوت الاتجاهات أو الحدود التركيبية أو عدم اليقين. لا تستخدمه للتنبؤ الميداني قبل التحقق القانوني ببيانات حقيقية وإجراء تقييم مكاني محجوب.
