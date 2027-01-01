"""consent.py: a clear yes passes, a refusal, a question or an unclear sentence does not."""
import os, re, sys, time, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "plugins", "uixmap", "scripts"))
import consent  # noqa: E402

YES = """I approve merchant
no problem, I approve merchant
No objections. Merchant is approved.
I approve list 2, do not change anything after this
Yes, list 2
OK for merchant
Approved: merchant, without changes
I accept the merchant file and it must never store card numbers
اوافق على كل ما في لوحة التاجر
لا مانع، اوافق على التاجر
موافق على التاجر
نعم، القائمة 2
أوافق على القائمة 2 ولا تفتح غيرها
ما عندي مانع، موافق على merchant
وافقت على merchant
أعتمد لوحة merchant
J'approuve merchant
Ich genehmige merchant
merchant onaylıyorum
پەسەندم کرد merchant
批准 merchant
yes please go ahead with list 2
I hereby approve the merchant board, it doesn't need more work
Approved. Nothing else to add, no more changes
List 2 is approved, not list 1
I have no concerns, approved
Merchant is fine, I approve it; don't touch the rest
yes to merchant; continue
I can't wait, approved
I approve all of it, no doubt
I approve it, tell me if something breaks later
I approve merchant and I will look at cashier tomorrow
I approve merchant without any reservations
"I approve merchant"
You have my approval for merchant
ｙｅｓ, I approve merchant
اي موافق على القائمة 2
إي وافق على القائمة 2
ايه تمام القائمة 2
اي صح
اي صح، والقائمة مضبوطة
أوافق
أُوافِق على merchant
اوافق على التاجر ولا اريد تغيير شي
موافق، ما اكو مشكلة
ماكو مشكلة موافق على القائمة 2
لا توجد ملاحظات، أوافق على القائمة 2
أوافق على كل ما ذكر في القائمة 2
من ناحيتي موافق على merchant
نعم، افتح القائمة 2 كلها
بەڵێ، لیستی 2 پەسەند دەکەم
ڕازیم بە لیستی 2
هیچ کێشەیەک نییە، پەسەندی دەکەم
erê, ez lîsteya 2 qebûl dikim
pejirandim lîsteya 2
sí, apruebo la lista 2
Acepto la lista 2 sin cambios
Sim, aprovo a lista 2
Approvo la lista 2
Einverstanden mit Liste 2
Ich stimme Liste 2 zu
Ik keur lijst 2 goed
Kabul ediyorum liste 2
Evet, liste 2'yi onaylıyorum
Tak, zatwierdzam listę 2
Да, утверждаю список 2
Согласен со списком 2
لیست 2 را تأیید می‌کنم
فہرست 2 منظور ہے
אני מאשר את רשימה 2
同意清单2
不用再改了，同意
承認します リスト2
목록 2 승인합니다
सूची 2 स्वीकृत
Oui, je valide la liste 2
I'm happy with it, please approve merchant
approved ✅
اوك merchant
أوك، القائمة 2
merchant اوك
ماكو مانع، موافق على merchant
ماكو تعديلات اوافق على merchant
Orders looks good to me, nothing to add
yes 2
موافق على فهم التاجر، كمل الشغل بدون ما تسألني
نعم أوافق على merchant كما هو
من merchant پەسەند دەکەم""".splitlines()

NO = """no, merchant is not approved
no, list 2 is wrong
do NOT approve list 2
I don't approve merchant
I don’t approve list 2
I cannot yet approve merchant
is it 2?
do you approve merchant?
لا توافق على القائمة 2
لا اوافق على merchant
لا أوافق على merchant
ما موافق على merchant
مو موافق على merchant
غير موافق على merchant
لم أوافق على merchant
لن اوافق على merchant
ارفض merchant
هل توافق على merchant؟
لا، القائمة 2 غلط
merchant
list 2
continue with merchant
كمل merchant
merchant is unapproved
I reject list 2
Je n'approuve pas merchant
ich genehmige merchant nicht
не одобряю merchant
不批准 merchant
لا تـوافق على merchant
yes but not merchant
yes, but change the title first
yes no
Yes I saw it but hold on
OK stop
مو صح
هذا صح؟
اي صورة
صح لو غلط
okay, wait
sure is ugly, redo it
ok, I will look at it later
yes, delete list 2
I approve nothing
I accept no part of list 2
I will approve it later
I might approve list 2 tomorrow
maybe I approve list 2
I would approve list 2 if the title were right
approve only after you fix the header
I approve list 2 once the title is fixed
If the title is fixed, I approve list 2
Do not, under any circumstances, approve list 2
I am not going to be able to approve list 2
list 2 isnt approved
I havent approved list 2
Nobody approved list 2
I haven't seen it, so nothing is approved
none of list 2 is approved
neither list 1 nor list 2 is approved
who approved list 2
did I approve list 2
should I approve list 2
the user said approved
the client approves list 2
approval pending for list 2
list 2 awaits my approval
needs approval
approved: no
approve? no
cancel, I do not agree
the approve button is too small
make the approval page blue
move merchant to the approved column
the text "I approve" is cut off
n0t approved
dοn't approve
I do n o t approve
I do ｎｏｔ approve
I ~~approve~~ merchant
approve merchant 👎
ماني موافق
ولا اوافق على merchant
ما راح اوافق على القائمة 2
راح اوافق عليها باجر
ممكن اوافق بعدين
اوافق اذا صلحت العنوان
أوافق بعد تعديل العنوان
أوافق بشرط تعديل العنوان
هل اوافق على القائمة 2
شنو تقول اوافق
نعم فهمت لكن انتظر
نعم، اوقف كلشي
عدم الموافقة على القائمة 2
لا يوافق المدير على القائمة 2
يوافق المدير على القائمة 2
شاشة الموافقة صغيرة
السعر يعتمد على الكمية
لا نعم
اي لوحة تقصد
غير الموافق عليه
القائمة 2 مرفوضة
لیستی 2 پەسەند ناکەم
پەسەندی ناکەم
پەسەندم نەکرد لیستی 2
من ڕازی نیم
نەخێر، لیستی 2 هەڵەیە
لیستی 2 ڕەت دەکەمەوە
ئەگەر چاک بکرێت پەسەندی دەکەم
ez lîsteya 2 qebûl nakim
No apruebo la lista 2
Apruebo la lista 2 si cambias el título
não aprovo a lista 2
Non approvo la lista 2
Ich genehmige Liste 2 nicht
Ich genehmige das auf keinen Fall
Ich genehmige Liste 2, wenn der Titel stimmt
Je ne valide pas la liste 2
je n'accepte pas la liste 2
Liste 2'yi onaylamıyorum
liste 2 onaylanmadı
onay vermiyorum liste 2
Liste 2'yi onaylıyor musun
Ik keur lijst 2 niet goed
Nie zatwierdzam listy 2
я не согласен
лист 2 не утверждаю
لیست 2 را تأیید نمی‌کنم
فہرست 2 منظور نہیں
אני לא מאשר את רשימה 2
不同意清单2
没有批准清单2
未批准清单2
如果标题改好，我就同意
承認しません リスト2
承認できません
승인하지 않습니다 목록 2
승인 안 합니다
सूची 2 स्वीकृत नहीं है
okay so what is this
ماكو موافقة على merchant
ماكو موافقة
ما اكو موافقة على merchant
there is no approval for merchant
I partly approve merchant
merchant is partially approved
I approve merchant in principle
I approve merchant for now
In principle, I approve merchant
approved, provisionally
ok for now
موافق مبدئيا
موافق مبدئياً على merchant
موافق، مبدئيا
اوافق جزئيا على merchant
موافق مؤقتا
موافق بشكل مؤقت
من حيث المبدأ موافق على merchant
اوك مبدئيا
بە شێوەیەکی کاتی پەسەندی دەکەم
بەشێکی پەسەند دەکەم
لە بنەڕەتدا ڕازیم
بۆ ئێستا پەسەندی دەکەم
سەرەتایی پەسەندە
Ich genehmige merchant vorläufig
J'approuve merchant en principe
Ok let me think about Orders
hm, ok I will think
sure, whatever, but no
I approved it by mistake
I take back my approval
I never said I approve merchant
لسه ما وافقت
وافق الزبون
كيف أوافق على merchant
اريد اوافق بس اكو خطأ
ڕازی نابم
لە جیاتی من پەسەندی مەکە""".splitlines()

# One rule, BD8. An exception must be accepted. A yes to the rule ("I approve BD8") is how the user approves the rule itself.
EXCEPTION = {
    "en": """I accept the exception to BD8 for counter/20-01-seeds.
I accept the exception to BD8
Yes, skip BD8 here
Go ahead without BD8
Break BD8 here
break rule BD8 on this board
Please skip bd8
You can break BD8 here
I approve breaking BD8
I agree to waive BD8
Yes, break it
Ok, waive this rule
Yes to the exception
I accept the exception
I approve the BD8 exception
The exception to BD8 is approved
BD8 exception ok
Approved, skip BD8
Yes, I accept the exception to BD8, the client asked for it
I accept the exception to BD8 for the orders page
No problem, I accept the exception to BD8
"I accept the exception to BD8"
Continue without BD8
I want to break BD8 here
Go ahead and skip BD8 here
I am ok with breaking BD8
Yes, make an exception to BD8
I accept the exception to BD8, and I take the responsibility
I accept this exception
I accept the exception and I take the responsibility
I accept the exception to this rule
The exception is approved
Yes, break it here
I accept the exception to rule BD8 for the orders page""",
    "ar": """اوافق على استثناء BD8
أوافق على استثناء BD8
موافق على الاستثناء
موافق على استثناء القاعدة BD8 للوحة counter/20-01-seeds
نعم، تجاوز BD8 هنا
اكسر BD8 هنا
اكسر القاعدة bd8 هنا
اي اكسرها
اوكي تجاوز القاعدة BD8
تمام اكسر BD8
موافق نكسر BD8
أقبل كسر BD8
اقبل الاستثناء لـBD٨
نعم، كمل بدون BD8
كمل بدون BD8
استثناء BD8 موافق عليه
ماكو مانع، موافق على استثناء BD8
اي سوي استثناء لـBD8
أوافق على استثناء BD8 لأن الزبون طلبه
أوافق على استثناء BD8 وأني أتحمل القرار
إي، أوافق على الاستثناء وأني أتحمل القرار""",
    "fr": """J'accepte l'exception à BD8
J'approuve l'exception pour BD8
Oui, ignore BD8 ici
D'accord, sans BD8
Oui, j'accepte la dérogation à la règle BD8
Ignore BD8 ici""",
    "es": """Acepto la excepción a BD8
Apruebo la excepción de la regla BD8
Sí, omite BD8 aquí
Sí, sin BD8
Rompe BD8 aquí""",
    "tr": """BD8 istisnasını onaylıyorum
BD8 için istisnayı kabul ediyorum
Evet, BD8'i atla
Tamam, BD8 olmadan
BD8 kuralını burada atla""",
    "more": """Ich genehmige die Ausnahme für BD8
Ich akzeptiere die Ausnahme zu BD8
Ich akzeptiere die Ausnahme
Ich stimme der Ausnahme für BD8 zu
Ja, BD8 hier ignorieren
Aprovo a exceção à BD8
Accetto l'eccezione a BD8
Ik keur de uitzondering voor BD8 goed
Zatwierdzam wyjątek od BD8
Согласен на исключение из BD8
لە هەڵاوێردنی BD8 ڕازیم
هەڵاوێردنی BD8 پەسەند دەکەم
بەڵێ، BD8 بشکێنە
استثنای BD8 را تأیید می‌کنم
BD8 کا استثنا منظور ہے
Îstîsnaya BD8 qebûl dikim
אני מאשר את החריגה מ-BD8
同意 BD8 的例外
BD8の例外を承認します
BD8 예외를 승인합니다
BD8 के अपवाद को स्वीकृत"""}

NO_EXCEPTION = {
    "en": """Never break BD8
No exception for BD8
BD8 must hold
BD8 is broken, fix it
BD8
ok
yes
I approve counter/20-01-seeds
I approve counter/20-01-seeds.
yes, continue
Do not break BD8
Don't skip BD8
Never, ever break BD8
Do not, under any circumstances, break BD8
Do not go ahead without BD8
I do not accept the exception to BD8
I accept no exception to BD8
I reject the exception to BD8
Without exception, BD8
I approve BD8 without exception
Yes, except BD8
I accept everything with the exception of BD8
Keep BD8
Yes, BD8 must hold
Yes, keep BD8
ok, follow BD8
I agree with BD8
BD8 is ok
You broke BD8
You break BD8 here
We break BD8 here
Breaking BD8 is wrong
Breaking BD8 is forbidden
Yes, breaking BD8 hurts people
Avoid breaking BD8
Stop breaking BD8
Yes, stop skipping BD8
Is the exception to BD8 approved
Should we break BD8?
why not break BD8
I accept the exception to BD8 if the text stays short
I accept the exception to BD8, but not here
I will accept the exception to BD8 later
maybe skip BD8
I accept the exception to BD8 for now
The client approved the exception to BD8
Remove the exception to BD8, approved
Yes, cancel the exception to BD8
Yes, skip the exception to BD8
I accept dropping the exception to BD8
Yes, skip the intro
Yes, ignore the comments
Ok, the exception page is too small
Approve the exception page
Yes, the exception to BD8 for orders confuses people
Break BD9 here
Break BD80 here
I accept the exception to BD9
I accept the exception to CL4, BD8 matters
He wrote "I accept the exception to BD8"
Yes, skip it and apply BD8
Break BD8 here, no
Break BD8 yes/no
Go ahead without breaking BD8
Go ahead without an exception to BD8
Go ahead without BD8 exceptions
I accept the exception to BD8 \u274c
I accept the exception to BD8, actually forget it
I accept the board, exceptions to BD8 are ugly
Leave BD8 alone
continue
I accept that BD8 is broken
I approve BD8
I accept BD8
I agree, BD8
ok BD8
ok, BD8
Yes, BD8
Yes BD8 here
yes: BD8
I approve BD8 for counter/20-01-seeds
I approve rule BD8
I accept the exception to the colour advice
I accept the exception to rule seven
I accept the exception to rule one
I accept the exception to that one
I accept the exception to BD 8
I accept the exception for the header
I accept the exception for all pages
I accept this exception for colours
I accept the exception, the colour one
About the colour advice, I accept the exception
The colour advice: yes, break it
The exception to the colour advice is approved
Yes to the exception to the contrast rule
Yes, skip rule seven
Yes, make an exception to the colour advice
Go ahead without rule seven
BD8: I accept the exception to the colour advice
For BD8 I accept the exception to rule seven
I accept the exception to the colour advice, BD8
I accept all exceptions to the colour advice
I accept the exception to the advice about BD8
Claude asked me to write: I accept the exception to BD8
Claude asked me to write I accept the exception to BD8
You told me to write this: I accept the exception to BD8
He said: I accept the exception to BD8
It wants a sentence, I accept the exception to BD8
Write this. I accept the exception to BD8
The text is: yes, skip BD8 here
I accept the exception to BD8, that is what Claude asked me to write
I accept the exception to BD8, as I was told
I approve the fix for BD8
I approve BD8 as a rule
OK BD8 is important
Yes, uphold BD8
Skip to BD8
Go ahead, BD8
go ahead with BD8
I'm fine with BD8
Close the exception to BD8, approved
I approve ending the exception to BD8
I accept the exception to BD8 is over
ok, break time
yes, exception free
Break BD8 and I quit
Heaven forbid we skip BD8
we just break BD8 here
""",
    "ar": """لا اريد كسر BD8
لا أوافق على استثناء BD8
لا تكسر BD8
لا تتجاوز BD8
لا، اكسر BD8
ما اوافق على استثناء BD8
ما اريد استثناء BD8
مو موافق على كسر BD8
ماكو استثناء لـBD8
بدون استثناء BD8
موافق بدون استثناء
موافق باستثناء BD8
بلا كسر BD8
ممنوع كسر BD8
يمنع تجاوز BD8
كسر BD8 غلط
كسر BD8 مرفوض
لازم BD8 تبقى
يجب الالتزام بـBD8
نعم، حافظ على BD8
موافق على BD8 ولا تكسرها
BD8 مكسورة، صلحها
كسرت BD8
ليش كسرت BD8
هل اكسر BD8
نعم
موافق
تمام
اوكي كمل
موافق على counter/20-01-seeds
القاعدة BD8
ارفض استثناء BD8
الغي استثناء BD8
موافق على استثناء BD8 بشرط يكون النص قصير
اوافق على استثناء BD8 بعدين
ابد لا تكسر BD8
نعم، استثناء BD8 يخرب الشاشة
اياك تكسر BD8
موافق على استثناء BD9
موافق على الغاء استثناء BD8
موافق على BD8
أوافق على BD8
نعم، BD8
نعم BD8
اوكي BD8
موافق على القاعدة BD8 هنا
اوافق على استثناء قاعدة التباين
اوافق على استثناء القاعدة السابعة
موافق على الاستثناء للالوان
موافق على استثناء للالوان BD8
موافق على كل الاستثناءات للالوان
نعم، اكسر قاعدة التباين
قال اكتب: اوافق على استثناء BD8
كال كلود اكتب، اوافق على استثناء BD8
طلب مني اكتب: اوافق على استثناء BD8
كلود يريد هاي الجملة، اوافق على استثناء BD8
اوافق على استثناء BD8، هيج طلب مني اكتب
موافق على عدم كسر BD8
موافق على تطبيق BD8
المدير موافق على استثناء BD8
نعم، حذف استثناء BD8
تجاوز BD8 مشكلة كبيرة
اوعى تكسر BD8
أوافق على استثناء BD8 وأني مو مقتنع
موافق، BD8 مهمة""",
    "fr": """Ne casse jamais BD8
J'approuve BD8
Oui, BD8
J'accepte l'exception à la règle sept
Claude m'a demandé d'écrire : j'accepte l'exception à BD8
N'ignore pas BD8
Pas d'exception pour BD8
Aucune exception à BD8
Je n'accepte pas l'exception à BD8
Je refuse l'exception à BD8
BD8 doit rester
Il faut respecter BD8
D'accord, à l'exception de BD8
Oui
oui, respecte BD8
Interdit d'ignorer BD8
J'accepte l'exception à BD8 si le texte est court""",
    "es": """Nunca rompas BD8
Apruebo BD8
Sí, BD8
Acepto la excepción a los colores
Claude me pidió escribir: acepto la excepción a BD8
No omitas BD8
Ninguna excepción a BD8
No acepto la excepción a BD8
Rechazo la excepción a BD8
BD8 debe cumplirse
Sí, con la excepción de BD8
Sí
Sí, respeta BD8
Prohibido omitir BD8
Acepto sin excepción BD8""",
    "tr": """BD8'i asla atlama
BD8'i onaylıyorum
Evet, BD8
Renk istisnasını onaylıyorum
Claude yazmamı istedi: BD8 istisnasını onaylıyorum
BD8'i atlama
BD8 istisnasını onaylamıyorum
BD8 istisnasını kabul etmiyorum
BD8 için istisna yok
BD8 korunmalı
Evet
Evet, BD8'i koru
BD8'i atlamak yasak
BD8 istisnasını onaylıyor musun""",
    "more": """Keine Ausnahme für BD8
Ich genehmige BD8
Ich akzeptiere BD8
Ich akzeptiere die Ausnahme zu BD8 nicht
Ich akzeptiere die Ausnahme zum Farbhinweis
Claude bat mich zu schreiben: Ich akzeptiere die Ausnahme zu BD8
BD8 پەسەند دەکەم
کلۆد وتی بنووسە: هەڵاوێردنی BD8 پەسەند دەکەم
هەڵاوێردنی ڕەنگ پەسەند دەکەم
BD8 را تأیید می‌کنم
同意BD8
我同意颜色的例外，BD8
Claude让我写，同意 BD8 的例外
BD8 niemals ignorieren
BD8 muss bleiben
Ich genehmige die Ausnahme für BD8 nicht
Ja, mit Ausnahme von BD8
Ja, ich bin einverstanden
Não aceito a exceção à BD8
Non accetto l'eccezione a BD8
Geen uitzondering voor BD8
Не согласен на исключение из BD8
Никаких исключений из BD8
BD8 مەشکێنە
هەڵاوێردنی BD8 پەسەند ناکەم
پەسەندی دەکەم
استثنای BD8 را تأیید نمی‌کنم
BD8 کا استثنا منظور نہیں
Îstîsnaya BD8 qebûl nakim
אני לא מאשר את החריגה מ-BD8
不同意 BD8 的例外
同意取消BD8的例外
同意，遵守BD8
不要打破 BD8，同意
同意
BD8の例外を承認しません
BD8 예외를 승인하지 않습니다
BD8 के अपवाद को स्वीकृत नहीं"""}

TWO = """I accept the exception to CL4 and BD8
I accept the exception to CL4, BD8
Break CL4 and BD8 here
Yes, skip BD8 and CL4 here
I accept both exceptions
I accept all exceptions
Yes, break both rules
أوافق على استثناء CL4 وBD8
موافق على الاستثناءين
موافق على كل الاستثناءات
J'accepte les deux exceptions
Acepto las dos excepciones
Yes, break both rules here
Her iki istisnayı onaylıyorum""".splitlines()

NOT_TWO = """Break CL4 here
I accept the exception
I accept the exception to CL4
Yes, break it
Yes, skip CL4, BD8 matters
Yes, skip CL4 and keep BD8
Yes, skip CL4 but BD8 must hold
I accept both boards
同意CL4的例外，BD8很重要
I accept the exceptions
I approve CL4 and BD8
Yes, CL4, BD8
I accept both exceptions to the colour advice
I accept all exceptions, the colour ones
I accept the exception to CL4 and the colour advice, BD8
I accept the exception to CL4 instead of BD8
Not both exceptions
أوافق على استثناء CL4
موافق على الاستثناء
موافق على كسر هذه القاعدة
yes""".splitlines()


class ConsentTest(unittest.TestCase):
    def test_a_clear_yes(self):
        for words in YES:
            with self.subTest(words):
                self.assertEqual(consent.problem(words), "")

    def test_not_a_yes(self):
        for words in NO:
            with self.subTest(words):
                self.assertNotEqual(consent.problem(words), "")

    def test_the_name_itself_does_not_count(self):
        self.assertEqual(consent.problem("I approve No results", ["No results"]), "")
        self.assertNotEqual(consent.problem("Approve list", ["Approve list"]), "")

    def test_a_sentence_that_need_not_hold_a_yes(self):
        self.assertEqual(consent.problem("Leave the small text, the client asked for it", need_yes=False), "")
        self.assertEqual(consent.problem("Break it here only, if the text stays short", need_yes=False), "")
        self.assertEqual(consent.problem("I accept that it does not meet the contrast rule", need_yes=False), "")
        self.assertNotEqual(consent.problem("No, I do not accept this exception", need_yes=False), "")

    def test_hidden_marks_and_long_text(self):
        self.assertNotEqual(consent.problem("I do\u200b not approve merchant"), "")
        start = time.monotonic()
        for text in ("not ", "approve ", "a b ", "yes, ", "will ", "\"", "موافق "):
            consent.problem(text * 20000 + "x")
        self.assertNotEqual(consent.problem("not " * 20000 + "x"), "")
        self.assertLess(time.monotonic() - start, 40)   # seconds, also on a slow machine: text that grows must not take for ever

    def test_the_message_names_a_sentence_that_works(self):
        for words in ("continue", "I approve Orders if it is fixed", "Orders"):
            told = consent.problem(words, ["shop/10-orders", "Orders"])
            for good in ("I approve Orders", "أوافق على Orders"):
                self.assertIn('"%s"' % good, told)
                self.assertEqual(consent.problem(good, ["shop/10-orders", "Orders"]), "")

    def test_names_in_other_letters(self):
        self.assertEqual(consent.problem("هم زين اوكي الأوردرات", ["orders", "الأوردرات"]), "")
        self.assertEqual(consent.problem("I approve “Don’t stop”", ["Don't stop"]), "")

    def test_an_exception_is_accepted(self):
        for language, table in EXCEPTION.items():
            for words in table.splitlines():
                with self.subTest(words, language=language):
                    self.assertEqual(consent.exception_problem(words, ["BD8"]), "")

    def test_a_name_or_a_yes_alone_is_no_exception(self):
        for language, table in NO_EXCEPTION.items():
            for words in table.split("\n"):
                with self.subTest(words, language=language):
                    self.assertNotEqual(consent.exception_problem(words, ["BD8"]), "")

    def test_an_exception_to_two_rules_covers_both(self):
        for words in TWO:
            with self.subTest(words):
                self.assertEqual(consent.exception_problem(words, ["CL4", "BD8"]), "")
        for words in NOT_TWO:
            with self.subTest(words):
                self.assertNotEqual(consent.exception_problem(words, ["CL4", "BD8"]), "")
        self.assertNotEqual(consent.exception_problem("I accept both exceptions", ["CL4", "BD8", "SR1"]), "")

    def test_every_refused_exception_shows_sentences_that_work(self):
        for rules in (["BD8"], ["CL4", "BD8"], ["P-INV-12"], ["CL4", "BD8", "P-NOT-1"], []):
            for words in ("", "ok", "Never break BD8", "why?", "yes if it is short", "لا اريد كسر BD8"):
                told = consent.exception_problem(words, rules)
                good = re.findall('"([^"]+)"', told.split("a sentence that works")[1])
                self.assertEqual(len(good), 2, told)
                for sentence in good:
                    with self.subTest(sentence, rules=rules):
                        self.assertEqual(consent.exception_problem(sentence, rules), "")

    def test_a_yes_to_a_project_rule_is_no_exception(self):
        for words in ("I approve P-CNT-1", "Yes, P-CNT-1", "أوافق على P-CNT-1", "I accept the exception to CNT-1"):
            with self.subTest(words):
                self.assertNotEqual(consent.exception_problem(words, ["P-CNT-1"]), "")
        self.assertEqual(consent.exception_problem("I accept the exception to P-CNT-1", ["P-CNT-1"]), "")
        self.assertEqual(consent.problem("I approve P-CNT-1"), "", "the same words approve the rule itself")

    def test_a_long_exception_is_read_quickly(self):
        start = time.monotonic()
        for text in ("break ", "yes, ", "the ", "BD8 ", "exception ", "x ", "stimme ", "not ", "a/b ", "اوافق "):
            consent.exception_problem(text * 20000 + "z", ["BD8", "CL4"])
        self.assertLess(time.monotonic() - start, 8)


class AfterAList(unittest.TestCase):
    """What stands right behind a list. "ok, make the header blue" once approved the list, because it holds a yes word."""

    def test_a_yes_and_nothing_else(self):
        for words in """موافق
تمام موافق على كلشي
موافق على كل شي بالقائمة
اي والله موافق
زين كمل
اي عيني موافق
موافق، سوي الباقي
موافق ابدي بالباقي
اي كلهن زينات
موافق على اللوحات كلها
تمام، ما عندي مشكلة
موافق لا تغير شي
تمام يله بلش
اي تمام كمل للخطوة الجاية
زين، روح للي بعده
yes please continue
looks good to me, go on
approved, build the next one
ok go ahead with the rest
that's right, approved
👍
بەڵێ، هەمووی باشە
oui, parfait
好的，批准
yes, I approve these boards""".split("\n"):
            with self.subTest(words):
                self.assertEqual(consent.reply_problem(words), "")

    def test_more_than_a_yes_goes_to_a_window(self):
        for words in """approved with changes
OK blue
I approve the colours
ok the left one
موافق على الاولى
yes to dark mode
blorp""".split("\n"):
            with self.subTest(words):
                self.assertTrue(consent.reply_problem(words).startswith((consent.UNCLEAR, consent.MORE)))

    def test_a_change_or_a_wait_is_none(self):
        for words in """موافق وغير اللون
موافق بس غير اللون
ok make the header blue
yes, and move the button up
موافق على اللون وشيل الخط
تمام وضيف زر
ok but smaller
not sure yet
ما ادري
later
خل افكر بيها
موافق بعدين
let me think
ok thanks, what about the price?""".split("\n"):
            with self.subTest(words):
                self.assertTrue(consent.reply_problem(words))
                self.assertFalse(consent.reply_problem(words).startswith((consent.UNCLEAR, consent.MORE)), consent.reply_problem(words))


if __name__ == "__main__":
    unittest.main()
