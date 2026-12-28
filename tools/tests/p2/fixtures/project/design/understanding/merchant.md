<!-- uixmap:understanding v1 interface=merchant -->
<!-- s:what -->
لوحة يشتغل عليها التاجر وموظفيه على الطلبات.

<!-- s:who -->
- التاجر وموظفيه، هذا شغلهم اليومي `apps/merchant/src/router/index.ts:2`
- يستخدموها طول اليوم `user: we live in this screen all day; every day`

<!-- s:tasks -->
- يلكون الطلب ويتابعون حالته `apps/merchant/src/pages/orders/index.vue:2`

<!-- s:device -->
- الحاسبة والموبايل `user: computer in the shop, phone outside`
- الاتصال (unknown)

<!-- s:mistake -->
- ارجاع المبلغ بالغلط يكلف فلوس `apps/merchant/src/pages/orders/index.vue:2`

<!-- s:data -->
- 50 طلب بالصفحة `apps/merchant/src/pages/orders/index.vue:5`

<!-- s:people -->
- المالك والموظف `api/auth/roles.cs:3-4`
- عربي وانكليزي `apps/merchant/src/i18n/ar.json:1`; `apps/merchant/src/i18n/en.json:1`

<!-- s:screens -->
- `orders-list` قائمة الطلبات، بحث وجدول
  وصفحات `apps/merchant/src/pages/orders/index.vue:1`
- order-details: تفاصيل الطلب `apps/merchant/src/pages/orders/details.vue:1`

<!-- s:boards -->
- رسالة تأكيد قبل ارجاع المبلغ `apps/merchant/src/pages/orders/index.vue:2`

<!-- s:ask -->
- الاتصال: T-net@merchant

<!-- s:unread -->
- apps/merchant/.env: ملف سري
