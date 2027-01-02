"""Is a sentence of the user a yes? One check for every script that stores an approval.

This is the second guard. The first is the hook that shows the sentence to the user and asks. A sentence that
cannot be read as a clear yes is refused: asking once more costs little, a false approval costs a lot.
So do not grow the word lists for every good sentence that is refused: the message names a sentence that works.
Standard library only, and no import from the other scripts.

The text is cut into clauses at commas, full stops and "and". A "no" word counts only in the clause of the yes,
so "I approve it, do not change anything" is a yes and "do not, please, approve it" is not.
"""

import re
import unicodedata

_W, _E = r"(?<!\w)(?:", r")(?!\w)"


def _words(pattern):
    return re.compile(_W + pattern + _E, re.I)


# Words that say yes. Third persons ("the client approves", "يوافق المدير") and nouns ("the approval page") are left out.
_VERB = (r"approved?|accept(?:ed)?|agreed?|confirmed|(?:i|we) confirm|(?:i am|i'm|we are|we're) approving|"
         r"(?:my|our|full) approval|approval (?:is )?(?:given|granted)|"
         r"approuv\w*|valid[eé](?!e?ur)\w*|accepte\w*|aprueb\w*|aprob\w*|aprov\w*|acept\w*|approvo|approvat\w*|approviamo|accetto|"
         r"genehmig(?!ung)\w*|freigegeben|einverstanden|zugestimmt|stimme\b[^\n]{0,60}\bzu|"
         r"keur\b[^\n]{0,60}\bgoed|goedgekeurd|akkoord|zatwierdz\w*|zgadzam si[eę]|akceptuj\w*|"
         r"onay(?!lan?m[aıi])l\w*|kabul (?:ediyor|ettim|ettik)\w*|"
         r"одобр(?!ени)\w*|утвержд(?!ени)\w*|утвердил\w*|соглас(?:ен|на|ны)|"
         r"[وف]?[أان]وافق\w*|[وف]?وافق(?:ت|نا|(?! ال))|موافق(?:ين|ون|ه|ة|ا)?|تمت الموافقة|[وف]?[أان]عتمد\w*|معتمد(?:ة|ه)?|تم اعتماد\w*|"
         r"[أا]قبل(?:ها|ه)?|مقبول(?:ة|ه)?|"
         r"پەسەند(?!کردن)\w*|پەسند(?!کردن)\w*|[ڕر]ازی(?:م|ین|ن)?|قبو[ڵل]\w*|قەبو[ڵل]\w*|"
         r"تایید\w*|تأیید\w*|موافقم|منظور(?=\s+(?:ہے|ہیں|کرتا|کرتی)|\s*$)|"
         r"qeb[uû]l\w*|pejirand\w*|מאשר\w*|מאושר\w*")
_WIDE = "批准|同意|承認|승인|동의|अनुमोदित|मंज़ूर|मंजूर|स्वीकृत|स्वीकार"
VERB = re.compile("%s%s%s|%s" % (_W, _VERB, _E, _WIDE), re.I)
# Short words count only at the start or the end of a clause: not in "the ok button".
_SHORT = (r"yes|yep|yeah|ok|okay|sure(?! (?:is|it|that|this|the|if))|go ahead|looks good(?: to me)?|lgtm|oui|d'accord|s[ií]|sim|ja|tak|evet|"
          r"tamam|da|да|er[eê]|bel[eê]|نعم|تمام|ماشي|(?:هم )?زين|صح|مضبوط|صحيح|[اأ]وكي?|حسنا|ايه?|إيه?|بەڵێ|بله|باشە|ہاں|جی ہاں|כן")
SHORT = re.compile(r"^\W*(?:%s)(?!\w)|(?<!\w)(?:%s)(?:\W+X)?\W*$" % (_SHORT, _SHORT), re.I)
ANY_CHANGE = re.compile(r"^\W*[اإ]ي\s+(?!القائمة|نعم|تمام|صح|مضبوط|صحيح|زين|ماشي)", re.I)          # "اي" is also "any"
# "yes" and then something else than going on.
OTHER_WISH = _words(r"let me|let's|think\w*|check|first|what|why|how|who|where|stop|wait|hold|later|redo|delete|remove|cancel|discard|undo|change|fix|wrong|ugly|bad|look at|i (?:see|saw|get it|"
                    r"understand|understood)|[اأ]?نتظر\w*|وق[فّ]\w*|[اأ]وقف\w*|[اأ]حذف\w*|غي[رّ]\w*|غلط|بعدين|فهمت|warte|attends?|espera|"
                    r"bekle|dur|ڕابگرە|بوەستە|چاوەڕێ\w*|هەڵە\w*")

# "No" words. They count before the yes.
_NOT = (r"no|not|n0t|never|cannot|without|\w+n't|dont|cant|wont|isnt|arent|wasnt|havent|hasnt|didnt|doesnt|wouldnt|couldnt|"
        r"nobody|no one|nothing|none|neither|nor|ne|pas|jamais|nicht|kein\w*|niemals|nie|niet|geen|non|não|nunca|jamás|tampoco|değil|"
        r"не|нет|ни|никогда|na|nakim|nîn\w*|"
        r"[وف]?(?:لا|لم|لن|ما|ليس\w*|لست\w*)|غير|عدم|مو|مش|مب|مهو?ب|ماني|مانى|ماكو|بدون|بلا|دون|رفض\w*|"
        r"نە|نا|ناکە\w*|نەکرد\w*|نەکراو\w*|نیم|نین|نیت|نیە|نییە|ناکرێ\w*|ناب\w*|نامەو\w*|مەکە\w*|هیچ|"
        r"نه|نمی\w*|نکرد\w*|نشد\w*|نیست\w*|نہیں|مت|לא|אין|בלי")
NOT = _words(_NOT)
# Words that say no after the yes as well, in languages where they come last, and "I approve nothing".
_LAST = (r"pas|jamais|rien|aucun\w*|nicht|kein\w*|niemals|niet|geen|değil|ver(?:m\w+)|nakim|"
         r"نە|نا|ناکە\w*|نەکرد\w*|نەکراو\w*|نیم|نین|نیت|نیە|نییە|ناکرێ\w*|ناب\w*|نامەو\w*|مەکە\w*|"
         r"نه|نمی\w*|نکرد\w*|نشد\w*|نیست\w*|نہیں|مت")
LAST = re.compile("%s%s%s|नहीं|नही|मत(?!\\w)" % (_W, _LAST, _E), re.I)
NEXT = re.compile(r"\W*%sno|not|nothing|none|neither|nobody|nada|nichts|niente|لا|ولا شي\w*%s" % (_W, _E), re.I)
WIDE_NO = re.compile(r"(?:不|没有?|沒有?|未|別|别)(?:能|会|會|予|被|获|獲)?(?:批准|同意|承認)|"
                     r"(?:承認|同意)[^\s,.]{0,8}(?:ません|ない|ず)|(?:승인|동의)\s*(?:하지|할 수|되지|안|못|불가|거부|보류)|(?:안|못|미|불)\s*(?:승인|동의)")
REJECT = _words(r"by mistake|mistakenly|by accident|(?:take|took|taking) back|بالغلط|بالخط[أا]|تراجعت|"
                r"disapprov\w*|disagree\w*|unapproved|reject(?:s|ed)?|refus(?:e|ed|es)|declin(?:e|ed|es)|withdraw\w*|revok\w*|"
                r"onay(?:lan?)?m[aıi]\w*|onays[ıi]z\w*|refus[eé]\w*|rechaz\w*|rejeit\w*|ablehn\w*|abgelehnt|отклон\w*|отказ\w*|"
                r"[أاني]?رفض\w*|مرفوض\w*|[أا]سحب\w*|[أا]لغ\w*|ڕەت\w*|رد می\w*|napejir\w*")
STARTS_NO = re.compile(r"\s*(?:no|nope|non|nein|nee|nie|não|нет|لا|كلا|لأ|نەخێر|نا|نه|na|לא)\s*(?:[,.;:!\n-]|$)", re.I)
EMOJI_NO = re.compile("[\u274c\u26d4\u270b\u2716\U0001f44e\U0001f6ab\U0001f6d1\U0001f645]")
STRUCK = re.compile("[\u0334-\u0338]|~~")
SPACED = re.compile(r"(?<!\w)(?:[^\W\d_] ){2,}[^\W\d_](?!\w)")
MIXED = re.compile(r"[a-z][\u0370-\u03ff\u0400-\u04ff]|[\u0370-\u03ff\u0400-\u04ff][a-z]", re.I)

# Harmless uses of a "no" word next to a yes.
HARMLESS = _words(
    r"no (?:problems?|objections?|worries|(?:more |further |other )?(?:changes|issues?|comments?|notes|remarks)|concerns?|doubts?)|"
    r"not bad|why not|can't wait|nothing (?:else|more|to add)(?: to \w+)?|"
    r"without (?:any |further )?(?:changes?|reservations?|hesitation|conditions?|comments?|doubt)|"
    r"(?:لا|ماكو|ما اكو|ما في|ما في[هش]|ما عندي|ما لدي|ليس لدي|ليست لدي|ليس عندي|لا توجد|لا يوجد) (?:[أا]ي )?"
    r"(?:مانع|مشكل[ةه]|بأس|باس|[اأإ]عتراض|ملاحظات|ملاحظ[ةه]|تعديل(?:ات)?|تغيير(?:ات)?|[اإ]شكال|شي)|"
    r"(?:بلا|بدون|من دون|دون) (?:[أا]ي )?(?:تعديل\w*|ملاحظات|تغيير\w*|شروط|شرط|تردد)|لو سمحت|"
    r"(?:هیچ )?(?:کێشەیەک|کێشە|گرفتێک|گرفت) (?:نییە|نیە)|sin (?:cambios|problemas?)|sem (?:mudanças|problemas?)|"
    r"sans (?:changements?|réserves?|problème)|pas de problème|kein problem|ohne änderungen|sorun yok|без изменений|"
    r"(?:i )?(?:would like|i'd like|want) to|i'd like to")
# A condition, a limit or a later yes. The first group counts in the clause of the yes and at the start of any clause.
CONDITION = _words(
    r"if|unless|until|till|once|provided|as long as|as soon as|depends|subject to|but|however|except|although|"
    r"(?:only )?(?:after|when) (?:you|we|i|it|the|that|this is|he|she|they|fix\w*)|only when|"
    r"(?<=\w )si|mais|sauf|quand|pero|cuando|excepto|salvo|wenn|falls|aber|sobald|nachdem|außer|mits|maar|mas|quando|"
    r"eğer|ama|fakat|ancak|если|но|когда|кроме|jeśli|jeżeli|ale|heke|eger|lê|"
    r"[اإ]ذا|لو|بشرط\w*|شرط|بعد ما|بعد(?! ذلك)|قبل ما|قبل [اأ]ن|[إا]لا|ل[كٰ]ا?ن|ولكن|بس|باستثناء|عدا|"
    r"ئەگەر|مەگەر|بەڵام|پاش|دوای|اگر|مگر|ولی|اما|لیکن|אם|אבל|רק")
WIDE_IF = re.compile("如果|除非|但是?|只要|もし|たら|ただし|만약|하면|되면|지만|अगर|यदि|लेकिन")
HEDGE = _words(
    r"later|tomorrow|soon|maybe|perhaps|probably|almost|nearly|pending|needs?|awaits?|awaiting|waits?|waiting|said|says|"
    r"(?:'ll|will|would|might|may|could|should|must|shall|going to|about to|ready to|to be)(?: \w+){0,2}? (?:approved?|accept|agree)|"
    r"peut-être|demain|quizás?|mañana|talvez|amanhã|vielleicht|forse|domani|misschien|belki|sonra|yarın|может|завтра|позже|może|jutro|"
    r"راح|رح|سوف|ممكن|يمكن|ربما|بعدين|باجر|بكر[ةه]|غدا|لاحقا|يحتاج|تحتاج|ينتظر|تنتظر|بانتظار|قال|قالت|"
    r"لەوانەیە|ڕەنگە|سبەی\w*|دواتر|شاید|فردا|بعدا|کل|אולי|מחר")
# A yes to a part, or only for a time.
PARTLY = _words(
    r"partly|partially|in part|in principle|for now|for the moment|provisional(?:ly)?|tentative(?:ly)?|temporar(?:y|ily)|conditionally|"
    r"mostly|en principe|en partie|provisoirement|im prinzip|teilweise|vorläufig|en principio|parcialmente|provisionalmente|"
    r"prensipte|kısmen|şimdilik|в принципе|частично|пока|"
    r"مبد[ئأ]يا?|جز[ئي]يا?|م[ؤو]قتا?|حاليا|من حيث المبد[أا]|من ناحية المبد[أا]|"
    r"بەشێک\w*|بەشەکی|کاتی|کاتیانە|بۆ ئێستا|جارێ|لە بنەڕەتدا|سەرەتایی\w*|bi qismî|ji bo niha")
QUESTION = re.compile("[?\u061f\uff1f\u037e]|(?:^|[^,])か$")
ASKS = re.compile(
    r"\W*(?:who|what|when|where|why|how|which|whether|should|shall|could|did|does|is|are|was|were|am|"
    r"(?:do|can|may|have|has|will|would) (?:i|you|we|they|he|she|the)|est-ce|dois-je|puis-je|soll|darf|"
    r"هل|[أا]?شنو|شلون|متى|ليش|لماذا|كيف|ماذا|منو|من (?:وافق|يوافق)|ئایا|کەی|چۆن|آیا|کیا|האם)(?!\w)|.*(?<!\w)onayl\w*\s+m[ıiuü]", re.I)
# A yes word that is the name of something on the screen, or that somebody else said.
THING = _words(r"(?:approved?|accept(?:ed)?|confirmed|yes|ok|okay) (?:button|screen|page|state|status|badge|flow|column|label|tab|icon|"
               r"dialog|colou?r|step|link|message|text)")
QUOTED = re.compile("\"[^\"]*\"|\u201c[^\u201d]*\u201d|\u00ab[^\u00bb]*\u00bb")
CUT = re.compile("[,.;:!\n\u060c\u061b\u06d4\uff0c\u3002\u3001\uff1b\uff01\u2013\u2014]+|\\s-+\\s|(?<!\\w)(?:and|y|et|und|en(?! (?:princip|partie))|ve|и|e|و|û)(?!\\w)|"
                 "(?<!\\w)[\u0648\u0641](?=(?:\u0644\u0627|\u0644\u0645|\u0644\u0646|\u0645\u0627|\u0645\u0648|\u0644\u064a\u0633)(?!\\w))", re.I)
MARKS = re.compile("[\u0640\u064b-\u0652\u0670\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")

NO = "the sentence says no"
UNCLEAR = "the sentence holds no clear yes"
LATER = "the sentence holds a condition, a limit or a later yes"
LONGEST = 600                       # letters of a sentence that accepts an exception
UNREADABLE = "the letters of the sentence cannot be read surely"


def _clean(text):
    text = MARKS.sub("", unicodedata.normalize("NFKC", MARKS.sub("", str(text or ""))))
    return re.sub(r"[^\S\n]+", " ", re.sub("[\u2018\u2019\u02bc\u00b4`]", "'", text))


def _says_no(clause):
    """A "no" that belongs to the yes of this clause."""
    if REJECT.search(clause) or WIDE_NO.search(clause):
        return True
    yes = list(VERB.finditer(clause))
    if not yes:
        return False
    if any(m.start() < yes[-1].start() for m in NOT.finditer(clause)) or LAST.search(clause, yes[0].start()):
        return True
    return any(NEXT.match(clause, m.end()) for m in yes)


def _ends_with_no(clause):
    last = re.search(r"([\w']+)\W*$", clause)
    return bool(last and NOT.fullmatch(last.group(1))) or bool(re.fullmatch(r"\W*do not\W*", clause, re.I))


def problem(words, names=(), need_yes=True):
    """Why this sentence is not a yes, in plain words, or "" when it is one.

    names: the names of the thing itself. They are taken out first, so that a board called "No results" does no harm.
    need_yes=False: only refuse a refusal or a question, for a sentence that need not hold a yes word.
    """
    text = _clean(words)
    for name in sorted({_clean(n).strip() for n in names if n} - {""}, key=len, reverse=True):
        text = re.sub(r"(?<!\w)%s(?!\w)" % re.escape(name), "\u25a1", text, flags=re.I)
    text = text.replace("\u25a1", "X").strip()
    name = next((str(n) for n in reversed(list(names)) if n), "...")
    works = "; a sentence that works: \"I approve %s\" or \"أوافق على %s\"" % (name, name)
    if not text:
        return "the sentence is empty"
    if QUESTION.search(text):
        return "the sentence is a question"
    if STRUCK.search(text) or EMOJI_NO.search(text):
        return NO
    if need_yes and (SPACED.search(text) or MIXED.search(text)):
        return UNREADABLE + works
    text = HARMLESS.sub(" ", text)
    if need_yes:
        whole = re.fullmatch("[\"\u201c\u00ab](.*)[\"\u201d\u00bb]\\W*", text, re.S)
        text = THING.sub(" X ", QUOTED.sub(" X ", whole.group(1) if whole else text))
    clauses = [part for part in CUT.split(text) if part.strip()]
    if STARTS_NO.match(text) or any(map(_says_no, clauses)):
        return NO
    if not need_yes:
        return ""
    strong = [part for part in clauses if VERB.search(part)]
    if strong and any(map(_ends_with_no, clauses)):
        return NO
    said = strong or [part for part in clauses if SHORT.search(part) and not ANY_CHANGE.match(part)]
    if not said:
        return UNCLEAR + works
    if any(map(ASKS.match, said)):
        return "the sentence is a question"
    if any(CONDITION.search(part) or WIDE_IF.search(part) or HEDGE.search(part) or PARTLY.search(part)
           for part in said) or any(
            CONDITION.match(part.strip()) or WIDE_IF.match(part.strip()) or PARTLY.match(part.strip())
            for part in clauses):
        return LATER + works
    if not strong and (OTHER_WISH.search(text) or any(map(_ends_with_no, clauses)) or any(map(NOT.search, said))):
        return UNCLEAR + works
    return ""


# Praise and "go on" right after the thing was shown. On their own they name nothing, so only reply_problem takes them.
PRAISE = re.compile("(?:\\W|(?<!\\w)(?:ممتاز[ةه]?|حلو[ةه]?|كلش|جد[اً]*|خوش|عاشت (?:[اأإ]يدك|الايادي)|رائع[ةه]?|روع[ةه]|مضبوط[ةه]?|كمل|[اأ]ستمر|يلا|يله|"
                    r"امشي|اعتمدها?|اعتمده|وافقت|زين[ةه]?|[اإ]يه?|زينات|كلهن|كلها|كلش زين|عجبني|عجبتني|هيج|شكرا|"
                    r"perfect|great|good|nice|love it|excellent|awesome|beautiful|done|continue|go on|next|ship it|proceed|very|thanks?|thank you|"
                    r"زۆر|باش[ە]?|جوان[ە]?|بەردەوام بە|دەستخۆش|سوپاس|parfait|génial|perfecto|genial|super|mükemmel|harika)(?!\\w))+", re.I)
THUMB = re.compile("[\U0001f44d\u2705\U0001f44c\u2714\U0001f4af]")


# A reply that only asks for something else: there is no doubt left to ask about.
WISH = re.compile(r"(?<!\w)[وف]?(?:غي[ّ]?ر\w*|بد[ّ]?ل\w*|صل[ّ]?ح\w*|عد[ّ]?ل\w*|شيل\w*|ضيف\w*|زيد\w*|كب[ّ]?ر\w*|صغ[ّ]?ر\w*|خل[ّ]?ي\w*|سو[ّ]?ي\w*|حط\w*|رج[ّ]?ع\w*|"
                  r"change|make|add|remove|fix|move|replace|use|try|بگۆڕ\w*|بیگۆڕ\w*)(?!\w)", re.I)
# A reply that puts the answer off.
WAIT = _words(r"not (?:so |very |really |quite )?sure|unsure|not yet|no idea|(?:i )?do(?: not|n't) know|later|(?:let me|i will|i'll|i need to) (?:think|see|look|check)|wait|hold on|"
              r"ما\s?[اأ]در[يى]|مدري|م[وا] مت[اأ]كد\w*|لست مت[اأ]كد\w*|لا [اأ]عرف|ما [اأ]عرف|بعدين|لس[هةا]|بعدني|خل\w* [اأ](?:فكر|شوف)\w*|دعني [اأ]\w+|[اأ]?نتظر\w*|لحظ[ةه]|"
              r"نازانم|دڵنیا نیم|دواتر|چاوەڕێ\w*")
# Going on after the yes, and "leave the rest as it is": no change to what was shown.
NO_CHANGE = _words(r"(?:do not|don't|no need to) (?:change|touch|add|remove) (?:anything|it|this|the rest|more)(?: else)?|[وف]?لا ت(?:غي[رّ]\w*|ضيف\w*|حذف\w*) (?:[أا]ي )?شي\w*")
GOES_ON = _words(r"[وف]?(?:سو[يّ]*|كم[ّ]?ل|[اأ]بد[يىأ]?|بل[ّ]?ش|[اأ]شتغل|[اأ]بن[يى]|روح|[اأ]نتقل|[اأ]مش[يى])(?: (?:ب|على|عل[يى]|ل|لل|ال[يى]))?(?: ?[بل]?(?:ال)?(?:باقي|بقي[ةه]|لي بعد[هةا]|شغل|بناء|خطو[ةه]|تالي|بعد[هةا]|لوحات|بوردات))?(?: (?:التالي[ةه]?|الباقي[ةه]?|الجاي[ةه]?))?|"
                 r"(?:start|begin|build|do|make|go to|move on to|on to|keep going|carry on)(?: (?:with|on|building|to))?(?: (?:it|(?:with |to )?the (?:next|rest)|next|now|others?))?(?: (?:one|step|boards?|work))?(?=\W*$|\W+(?:please|now)\W*$)|"
                 r"دەست پێ بکە|بەردەوام بە")
# Words that may stand around a yes and change nothing in it. Any word that is not here makes the reply more than a yes.
AROUND = _words(r"that's right|all right|the rest|i|we|it|its|it's|this|that|that's|these|those|the|a|an|all|everything|every|each|both|of|them|to|for|on|with|in|my|is|are|am|i'm|looks?|seems?|as|shown|lists?|boards?|pages?|screens?|files?|"
                r"understanding|rules?|now|just|so|then|please|you|can|may|have|has|and|also|absolutely|definitely|certainly|of course|totally|fully|really|fine|correct|exactly|alright|all right|hereby|number|"
                r"whole|plan|here|at|too|as is|clear|super|thx|well|work|job|x|"
                r"[وفبل]{0,2}(?:ال)?(?:كل|كلش[يى]?|كله?[اامن]?|كلهم|كلهن|كلها|شي|شيء|قائم[ةه]|لوح[ةه]|لوحات|بورد|بوردات|صفح[ةه]|صفحات|شاش[ةه]|ملف|فهم|قواعد|قاعد[ةه]|خط[ةه]|اقتراح|شكل|جميع|موجود|معروض|مذكور)|"
                r"عل[يى]|علي[هة]|عليها|عليهن|عليهم|هذا|هذه|هذي|هاي|هذن[يى]|ذني|هذول|ما|في|من|[اأ]نا|[اأآ]ني|نحن|[اأ]حنا|يعني|عيني|حبيبي|بي[هة]|بيها|به|بها|تماما|كامل[ةه]?|بالكامل|[اأ]كيد|طبعا|والله|[اإ]ن شاء الله|"
                r"يالله|هس[هةا]|ال[اآ]ن|خلاص|صار|توكل|لك|[اأ]قول لك|نفس|مالت\w*|همين|[اأ]يضا|و|الف|شكرا لك|هو|هي|هن|"
                r"هەموو\w*|لیست\w*|ئەم\w*|ئەو\w*|لە|بە|بۆ|دەکەم|دەکەین|کرد|من|م|"
                r"je|j|la|le|les|tout|tous|toutes|liste|todo|todos|todas|lista|el|los|las|ich|alles|die|der|das|mit|ez|hemû|lîste\w*|hepsi\w*|hepsini|tümünü|всё|все|список")
WIDE_AROUND = re.compile("[我们們全部都好的了您请請이저는를을합니다です。ますしはいのを]+")
_ANY_SHORT = _words(_SHORT)
_ONE_PRAISE = _words(r"ممتاز[ةه]?|حلو[ةه]?|كلش|جد[اً]*|خوش|عاشت (?:[اأإ]يدك|الايادي)|رائع[ةه]?|روع[ةه]|مضبوط[ةه]?|كمل|[اأ]ستمر|يلا|يله|امشي|اعتمدها?|اعتمده|زين(?:[ةه]|ات|ين)?|عجبني|عجبتني|هيج|شكرا|"
                     r"perfect|great|good|nice|love it|excellent|awesome|beautiful|done|continue|go on|next|ship it|proceed|very|thanks?|thank you|"
                     r"زۆر|باش[ە]?|جوان[ە]?|دەستخۆش|سوپاس|parfait|génial|perfecto|genial|mükemmel|harika")
MORE = "the reply says more than a yes"
OFF_TILL = "The reply puts the answer off"


def beside(words, names=()):
    """The words of a reply that are neither a yes, nor praise, nor a name of the list, nor harmless around them."""
    text = _clean(words)
    for name in sorted({_clean(n).strip() for n in names if n} - {""}, key=len, reverse=True):
        text = re.sub(r"(?<!\w)[وفبل]{0,2}%s(?!\w)" % re.escape(name), " , ", text, flags=re.I)
    for known in (HARMLESS, GOES_ON, VERB, _ANY_SHORT, _ONE_PRAISE, THUMB, AROUND, WIDE_AROUND):
        text = known.sub(" , ", text)
    return re.findall(r"[^\W\d_][\w'-]*", text)


def reply_problem(words, names=()):
    """Why a reply is no yes to the list that stood right before it, or "". The list says what it is about, the reply need not.

    A yes word is not enough: "ok, make the header blue" holds one too. Every other word has to be known as harmless.
    """
    text = NO_CHANGE.sub(" ", _clean(words)).strip()
    why = problem(text, names)
    if not why:
        left = beside(text, names)
        if not left:
            return ""
        return "The reply asks for a change" if WISH.search(" ".join(left)) else "%s (%s)" % (MORE, " ".join(left[:6]))
    if WAIT.search(text) and not why.startswith("the sentence is a question"):
        return OFF_TILL
    if not why.startswith(UNCLEAR):
        return why
    bare = THUMB.sub(" ", text)
    if (THUMB.search(text) or bare.strip()) and PRAISE.fullmatch(bare or " ") and not EMOJI_NO.search(text):
        return ""
    return "The reply asks for a change" if WISH.search(text) else why


# ---------------------------------------------------------------- an exception to a rule

# The other way round from above: here nothing passes because no bad word was found. Each word gets one letter, and the
# letters must form a sentence that accepts an exception. A word that is not in the lists is "x", which fits almost nowhere.
#   Y a yes verb        S a short yes       C "continue"          N exception            H breaking (a noun, or after a yes)
#   G break! (an order) L the same, behind it    W without             R a rule of the list   A all the rules   T it, this rule
#   Q make an exception t "for the ..." in one Arabic word
#   p please            f a small word      w with                c is, was              o page, board     x anything else
# M and D are N and A for exactly all or both of them: M all exceptions, D both exceptions, B both rules.
_LETTERS = {
    "N": r"exceptions?|waivers?|[وفبل]?(?:ال|لل)?[اأإآ]ستثنا(?:ء|ئي|ءات)?|d[ée]rogations?|excepci[oó]n(?:es)?|"
         r"exce[cç][aã]o|exceções|eccezion[ei]|derog[ah]e?|ausnahmen?|uitzondering(?:en)?|wyj[aą]tk\w*|wyj[aą]tek|исключени\w*|"
         r"istisna\w*|هەڵاوێر\w*|ئیستیسنا\w*|استثنا\w*|[iî]st[iî]sna\w*|ה?חריגה?",
    "H": r"breaking|skipping|waiving|ignoring|overriding|bypassing|[وفبل]?(?:ال)?كسر|[وفبل]?(?:ال)?مخالف[ةه]|"
         r"[نت]كسر|[نت]تجاوز|[نت]ستثني|[نت]تجاهل|(?:enfreindre|ignorer|contourner|casser)|omitir|ignorar|romper",
    "L": r"atla|çiğne|yoksay|بشکێنە|بشکێنن|تێپەڕێنە|بشکن|bişkîne|ignorieren|überspringen|brechen|olmadan",
    "G": r"break|skip|waive|ignore|override|bypass|[اأ]كسر|كس[رّ]ر|[وفبل]?(?:ال)?تجاوز|[اأ]?ستثني|استثن|تجاهل|تخط[يى]|خالف|"
         r"ignore[zr]?|enfrein\w*|contourne[zr]?|casse[zr]?|ignora|omite|omita|rompe|rompa|salta|infrangi|ignoriere\w*|überspring\w*|brich|"
         r"negeer|pomi[nń]|zignoruj|нарушь|пропусти|игнорируй",
    "W": r"without|بدون|بلا|من دون|من غير|sans|sin|sem|senza|ohne|zonder|bez|без|بەبێ|بێ|بدونِ|bêy|bê",
    "C": r"continue|proceed|carry on|do it|كمل\w*|[اأ]ستمر\w*|[اأ]شتغل\w*|امش[يى]|continue[zr]?|continúa|sigue|mach weiter|weiter|devam et",
    "T": r"it",
    "c": r"is|are|was|were|be|been|has|have|est|es|está|ist|sind|هو|هي|كان\w*|صار\w*",
    "w": r"with|mit|met|avec|con|com|z",
    "o": r"page|screen|board|list|button|project|interface",
    "p": r"please|just|then|so|you (?:can|may)|now|رجاءً?|من فضلك|يعني|يله|يلا|s'il (?:te|vous) plaît|por favor|bitte|lütfen|تکایە|لطفا",
    "f": r"i|we|the|a|an|this|that|these|to|for|from|of|on|in|at|here|also|hereby|my|our|own|rules?|only|one|"
         r"je|j|l|d|le|la|les|un|une|ce|cet|cette|ces|de|des|du|à|au|aux|pour|sur|dans|ici|règles?|qu|que|"
         r"yo|el|los|las|lo|una|esta|este|del|al|para|en|por|aquí|aqui|regla|regra|regola|eu|o|os|as|um|uma|da|do|das|dos|ao|"
         r"io|il|qui|di|della|dello|dell|per|alla|all|ai|ich|wir|der|die|das|den|dem|diese[rnms]?|eine?[rnms]?|für|von|zu|zur|hier|"
         r"regel|ik|het|deze|voor|op|się|sie|od|dla|tego|reguł\w*|zasady|я|мы|это|для|из|от|на|с|к|здесь|правил\w*|"
         r"bu|şu|bir|için|kural\w*|burada|ben|buna|nın|nin|nun|nün|ın|in|un|ün|yı|yi|ı|ez|li|ji|bo|vê|ev|rêgez\w*|dikim|dikin|"
         r"انا|اني|[آا]ني|نحن|احنا|عل[يى]|عن|من|[أا]ن|انه|في|هذا|هذه|هذي|هاي|[بل]?هذ[اه]|بهاي|[وفبل]|[بل]?(?:ال)?قاعد[ةه]|للقاعد[ةه]|"
         r"هنا|هنان[هة]|[بل]?(?:ال)?(?:لوح|شاش|صفح)[ةه]|عليه|عليها|كذلك|"
         r"من|لە|بە|بۆ|ئەم|ئەو|لێرە|لەسەر|یاسا\w*|ڕێسا\w*|دەکەم|دەکەین|ب|و|را|رو|این|قانون|قاعده|می|میکنم|میکنیم|برای|از|"
         r"کا|کی|کے|کو|ہے|ہیں|ہوں|کرتا|کرتی|میں|יש|אני|את|ל|של|מ|על|הכלל|כאן",
}
_LETTERS["t"] = r"هال\w+|(?:لل|بال)\w+"        # after the other letters, which know some of these words
_LETTER = [(letter, re.compile(pattern, re.I)) for letter, pattern in _LETTERS.items()]
_PHRASES = [(letter, _words(pattern)) for letter, pattern in (
    ("D", r"(?:both|the two|these two)(?: of)?(?: the| these)? (?:exceptions|waivers)|[كلا ]*(?:ال|لل)[اأإ]ستثنا[ءئ](?:ين|ان)|"
          r"(?:les|ces) deux (?:exceptions|dérogations)|(?:las|ambas|estas)(?: dos)? excepciones|as duas exceções|ambas as exceções|"
          r"entrambe le eccezioni|(?:die )?beiden? ausnahmen|her iki istisna\w*|هەردوو هەڵاوێر\w*"),
    ("M", r"(?:all|every|these)(?: of)?(?: the| these| those)?(?: two| three| four)? (?:exceptions?|waivers?)|"
          r"(?:كل|جميع|كاف[ةه]|هذه|هذي|هاي|ذني)(?: هذه)? (?:ال)?[اأإ]ستثناءات|الاستثناءات (?:كلها|جميعها)|"
          r"toutes (?:les|ces) (?:exceptions|dérogations)|todas (?:las|estas) excepciones|todas as exceções|tutte le eccezioni|"
          r"alle(?: diese)? ausnahmen|(?:tüm|bütün) istisna\w*|هەموو هەڵاوێر\w*"),
    ("B", r"both(?: of)?(?: the| these)? rules|both of them|them both|the two rules|القاعدتين|les deux règles|ambas reglas|"
          r"las dos reglas|beide regeln|her iki kural\w*"),
    ("A", r"(?:all|every)(?: of)?(?: the| these| those)? rules?|these rules|all of them|them all|(?:كل|جميع|هذه|هاي) القواعد|"
          r"toutes (?:les|ces) règles|todas (?:las|estas) reglas|alle regeln|(?:tüm|bütün) kurallar\w*"),
    ("x", r"(?:skip|break|ignore) (?:to|from|into|on|for|with)"), ("V", r"onay veriyor(?:um|uz)"),
    ("V", r"akzeptier(?:e|en|t)"),       # only here: the check of an approval keeps its own list
    ("Q", r"make (?:an |one )?exception|(?:سو[يى]?|[اأ]عمل|خل[يى]) (?:ال)?[اأإ]ستثناء|(?:fais|faites|faire) une exception|"
          r"(?:haz|hacer|haga) una excepción|mach(?:e|t|en)? eine ausnahme|istisna yap"),
    ("S", r"go ahead|looks good(?: to me)?|(?:i am|i'm|we are|we're) (?:ok(?:ay)?|fine|happy) (?:with|to)"),
    ("W", r"من دون|من غير"), ("C", r"carry on|do it|mach weiter|devam et"),
    ("T", r"(?:this|that|the) rule|(?:هذه |هاي |هذي |تلك )?القاعد[ةه]|cette règle|la règle|esta regla|la regla|diese regel|bu kuralı"),
    ("p", r"you (?:can|may)|من فضلك|s'il (?:te|vous) plaît|por favor"),
    ("S", r"d'accord|هم زين|جی ہاں|ok(?:ay)?|fine"))]
_ATTACHED = _words(r"([اأ]كسر|تجاوز|[اأ]?ستثني|تجاهل|خالف|تخطا)ها")
_SHORT_ONE = re.compile(_SHORT, re.I)
_SPLIT_VERB = _words(r"(?:stimme\b([^\n]{0,60}?)\bzu|keur\b([^\n]{0,60}?)\bgoed)")

# Words that speak against an exception, or for the rule. One of them anywhere, and the sentence is refused.
AGAINST = _words(
    r"must|should|shall|have to|has to|ought|need\w*|keep\w*|kept|hold\w*|stays?|remain\w*|respect\w*|follow\w*|obey\w*|comply|"
    r"enforce\w*|apply|applies|honou?r\w*|fix\w*|repair\w*|restor\w*|correct\w*|solve\w*|avoid\w*|prevent\w*|forbid\w*|forbade|"
    r"prohibit\w*|stop\w*|unaccept\w*|mistakes?|errors?|against|oppos\w*|object\w*|hate|dislike|instead|rather|zero|hardly|rarely|"
    r"seldom|barely|nowhere|unwilling|bann?(?:ed)?|illegal|disallow\w*|den(?:y|ied|ies)|veto\w*|leav(?:e|ing)|as (?:a|the) rule|forget|kidding|joking|"
    r"actually|revert\w*|broken|violat\w*|minus|zero|by (?:the|a|an|him|her|them|someone)|"
    r"لازم|يجب|ضروري\w*|واجب|ملزم\w*|[اأ]?لتزم\w*|ب?(?:ال)?[اإ]?التزام|نلتزم|حافظ\w*|نحافظ|احترم\w*|احترام|طب[قّ]\w*|نطب[قّ]\w*|تطبيق|"
    r"[اأينت]?صل[حّ]\w*|[اأينت]?عدل\w*|ممنوع\w*|[اينت]منع\w*|منع|[اينت]?تجنب\w*|حرام|خط[اأ]|غلط\w*|عيب|مكسور\w*|[اينت]نكسر\w*|"
    r"كسرت\w*|رج[عّ]\w*|[اأ]رجع\w*|[يت]بق[ىي]|[اأ]بق[ىي]\w*|[اأ]بد[اً]?|مستحيل|[اإ]يا[كه]\w*|حذار|[اأ]نتبه\w*|ضد|كافي|بط[لّ]\w*|"
    r"[اأ]ترك\w*|عوف\w*|سيئ?\w*|"
    r"sans exception|aucune?s?|évit\w*|interdi\w*|doi(?:s|t|vent)|faut|gard\w*|répar\w*|corrig\w*|mainten\w*|arrêt\w*|empêch\w*|"
    r"evit\w*|prohib\w*|proib\w*|vieta\w*|deb(?:e|en|es|ería)|dev(?:e|em|ono)|hay que|tiene que|tem que|respet\w*|respeit\w*|"
    r"rispett\w*|mant[eé]n\w*|mantien\w*|mantenha\w*|arregl\w*|corregg\w*|ningun\w*|ningún|nenhum\w*|nessun\w*|nada|niente|mai|"
    r"muss|müssen|soll\w*|darf|vermeid\w*|verb(?:o|ie)t\w*|behalt\w*|einhalt\w*|reparier\w*|korrigier\w*|niemand|moet\w*|"
    r"vermijd\w*|verbod\w*|houd\w*|herstel\w*|nooit|"
    r"musi\w*|nigdy|unikaj\w*|zakaz\w*|zachowaj\w*|napraw\w*|popraw\w*|żad\w*|долж\w*|нельзя|запре\w*|избега\w*|исправ\w*|"
    r"соблюда\w*|сохрани\w*|никак\w*|"
    r"asla|sakın|yasak\w*|gerek\w*|zorunda\w*|lazım|kaçın\w*|düzelt\w*|koru\w*|uygula\w*|uyul\w*|hiç\w*|olmaz|hayır|yok|"
    r"\w+m[ıiuü]yor\w*|(?!tamam)\w+(?:mam|mem|mayız|meyiz|maz|mez|mayın|meyin|masın|mesin)|(?:kır|atla|çiğne|yoksay)m[ae]\w*|"
    r"مەشکێن\w*|نەشکێن\w*|ناش\w*|نابێ\w*|قەدەغە\w*|پێویست\w*|دەبێ\w*|بپارێز\w*|چاک\w*|هەرگیز|بهێڵ\w*|"
    r"نباید|هرگز|باید|ممنوع|نشکن\w*|نکن\w*|حفظ|اصلاح|کبھی|ضروری|چاہیے|qet|divê|neşk\w*|nexwaz\w*|naxwaz\w*|qedexe|biparêz\w*|"
    r"אסור|חייב\w*|לעולם|תקן|לתקן|אל|בשום")
# "Everything with the exception of BD8" leaves the rule standing.
EXCEPT = _words(r"with (?:the |one |an |this )?exceptions? (?:of|for)|(?:à|a) l'exception d\w*|con (?:la )?excepción de\w*|com (?:a )?exceção d\w*|"
                r"con l'eccezione d\w*|(?:mit|unter) ausnahme|met uitzondering|z wyj[aą]tkiem|за исключением|ب[اأإ]ستثنا\w*|به استثنا\w*|"
                r"hariç|dışında|جگە لە|بێجگە\w*|به جز|بجز|ohne ausnahmen?|except\w* that")
WIDE_AGAINST = re.compile("不|没|沒|未|别|別|勿|莫|禁|必[须須]|无例外|無例外|除|保持|遵守|修|ない|なく|ません|守|直し|안 |못|않|말|금지|반드시|수정|"
                          "고치|유지|지켜|거부|नहीं|नही|मत|कभी|ज़रूरी|चाहिए|ठीक|बिना")
_WIDE_NAME = "例外|豁免|예외|अपवाद|छूट"
_WIDE_YES = re.compile("\\W*(?:はい|是的?|好的?|네|예|हाँ|हां)\\W*")
_WIDE_ACCEPTED = re.compile("^\\W*(?:(?:我|はい|是|好)\\W*)?(?:(?:批准|同意|承認|承认)[对對的\\sR和與与]{0,40}(?:%s)\\W*$|"
                            "[\\sRとの의와과केकाऔर]{0,40}(?:%s)[を을를को\\s]{0,4}(?:承認|同意|승인|동의|स्वीकृत|स्वीकार|मंज़ूर|मंजूर))"
                            % (_WIDE_NAME, _WIDE_NAME))
# Where a reason begins, which may say anything that speaks not against the exception.
_BECAUSE = _words(r"because|since|لأن\w*|لان\w*|parce qu\w*|car|porque|perché|weil|denn|omdat|потому|çünkü|چونکە|چون")
_TAKES_IT = _words(r"and (?:i|we) take (?:the |full |all )*(?:responsibility|blame|risk)|و(?:[اأآ]ن[يا] |نحن |[اأ]حنا )?[اأن]تحمل\w*(?: (?:ال)?(?:قرار|مسؤولي[ةه]|نتيج[ةه]))?")
# Somebody else's sentence. What stands before the acceptance may hold no unknown word at all, so this is for the rest.
REPORTED = _words(r"told|tells?|writes?|wrote|written|writing|typed?|typing|quot\w*|dictat\w*|(?:ask|want)(?:s|ed)? (?:me|us)|supposed|"
                  r"[اأ]?كتب\w*|[يت]كتب\w*|طلب\w* من[يا]|[يت]ريدني|[كگق]ال\w*|[كگق]لت\w*|[كگق]لي|[يت][كگق]ول\w*|"
                  r"écri\w*|dicté\w*|escrib\w*|escrit\w*|dijo|disse|scri(?:vere|tto)|schreib\w*|geschrieben|sagte?|gesagt|yaz\w*|dedi|"
                  r"написа\w*|сказа\w*|وتی|دەڵێت?|بنووس\w*|نووسی\w*|گفت\w*|بنویس\w*|نوشت\w*")
_PLACE = re.compile(r"(?<![\w/])([a-z][a-z0-9-]*)/([a-z0-9][a-z0-9-]*)(?![\w/])", re.I)

_R = "R(?:,?[fT]*R)*"                       # the rules of the list, one behind the other
# What is accepted: a word for the exception and, right behind it, the rule. Not "skip the intro", "the exception to rule seven".
_NAMED = "(?:[GHQNMD][fwT]*%s(?![xco])|%sf*[NMD](?!f*[xcot]))" % (_R, _R)
_ACCEPTS = [form.replace("@", _NAMED).replace("R+", _R) for form in (
    # I accept the exception to BD8. Approved, skip BD8.
    r"[fpwS,]*Y[fpwTo]*@",
    r"[fp,]*[SY][fpwTSY,]*[GHQ][fwT]*R+(?![xco])",
    r"[fp,]*[SY][fpwSY,]*@(?:[fwtR]|(?<=[ft])(?:o|xo|x(?=,|$)))*(?=,|$)",
    # The exception to BD8 is approved. BD8 istisnasını onaylıyorum.
    r"[fpST,]*(?:[NMDGHQ][fwT]*R+|R+f*[NMD])[fwTto]*c?f*Y",
    r"[fpT]*(?:[NMDGHQ][fwT]*R+|R+f*[NMD])[fwTto]*c?f*,?[SY][,f]*$",
    # Break BD8 here. BD8'i atla. Go ahead without BD8.
    r"[p,]*[GQ][fT]*R+[fpTtSYo,]*$", r"[fpSY,]*R+[f,T]*L[fpSYC,]*$",
    r"[fp,]*[SYC][fpSYC,]*W[fT]*R+[ftpo,]*$")]
# The same without a rule id: "I accept this exception", "yes, break it", "I accept both exceptions". It may name nothing else.
_PLAIN = r"[fpwSY,]*(?:[SY][fpwSY,]*(?:[%s](?:f?T)?|[GH]f*[%s]f*)|[SY]?,?f*[%s]c?f*,?[SY]f*)$"
_COVERS = {1: _PLAIN % ("NQM", "TA", "NM"), 2: _PLAIN % ("MD", "AB", "MD")}


def _named(text, rule):
    """The rule id as a word of its own. Arabic letters may touch it, as in "بـCL4", and so may an ending: "BD8'i"."""
    return re.compile(r"(?<![A-Za-z0-9_])(?<![A-Za-z0-9_]-)%s(?:'\w{1,4}(?!\w))?(?![A-Za-z0-9_]|-\w)" % re.escape(rule), re.I)


def _letters(text):
    """The sentence as one letter for each word; "," stands for the end of a clause. V is Y: CUT knows a word "y"."""
    text = _SPLIT_VERB.sub(lambda m: " \ue000V %s " % (m.group(1) or m.group(2)), text)
    text = _ATTACHED.sub(" \ue000G \ue000T ", text)
    for letter, pattern in _PHRASES:
        text = pattern.sub(" \ue000%s " % letter, text)
    text = _BECAUSE.sub(" , ", _TAKES_IT.sub(" , ", VERB.sub(" \ue000V ", text)))
    out = []
    for part in CUT.split(text):
        for mark, word in re.findall(r"\ue000([A-Za-z])|(\w+(?:-\w+)*)", part):
            out.append(mark.replace("V", "Y") or ("S" if _SHORT_ONE.fullmatch(word) else next(
                (letter for letter, pattern in _LETTER if pattern.fullmatch(word)), "x")))
        out.append(",")
    return "".join(out)


def _accepts(text, count, named):
    """True when the letters accept an exception that covers every rule. named: all of them stand in the sentence."""
    letters = re.sub(",+", ",", _letters(text)).strip(",")
    if not named:
        return bool(re.match(_COVERS.get(count, _PLAIN % ("M", "A", "M")), letters))
    found = [re.match(form, letters) for form in _ACCEPTS]
    clauses = [part for part in CUT.split(text) if part.strip() and not _WIDE_YES.fullmatch(part)]
    found.append(_WIDE_ACCEPTED.search(clauses[0].replace("\ue000", "") if clauses else ""))
    return any(match.group().count("R") >= count for match in found if match)


def exception_problem(words, rules):
    """Why this sentence does not let these rules be broken, or "" when it plainly accepts an exception to all of them.

    It needs a yes or an order, and always a word for the exception. A yes alone ("ok") names none, and a yes to the rule
    ("I approve BD8") is how the user approves the rule itself.
    """
    rules = list(dict.fromkeys(rules))
    to = " to " + ", ".join(rules) if rules else ""
    ar = "استثناء " + ", ".join(rules) if rules else "الاستثناء"
    works = "; a sentence that works: \"I accept the exception%s\" or \"أوافق على %s\"" % (to, ar)
    text = "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in _clean(words)[:LONGEST + 1]).strip()
    if len(text) > LONGEST:
        return "the sentence is too long to be read surely" + works
    names, missing = [], []
    for rule in sorted(rules, key=len, reverse=True):
        text, found = _named(text, rule).subn(" \ue000R ", text)
        (names if found else missing).append(rule)
    text = _PLACE.sub(lambda m: m.group() if any(map(NOT.fullmatch, m.groups())) else " here ", text)
    text = re.sub(" +", " ", text)
    plain = text.replace("\ue000R", "XX")
    wrong = problem(plain, need_yes=False)
    if wrong:
        return wrong + works
    if SPACED.search(plain) or MIXED.search(plain):
        return UNREADABLE + works
    if any(ASKS.match(part) for part in CUT.split(plain)) or re.search(r"\bwhy\b", plain, re.I):
        return "the sentence is a question" + works
    whole = re.fullmatch("[\"\u201c\u00ab](.*)[\"\u201d\u00bb]\\W*", text, re.S)
    text = HARMLESS.sub(" ", QUOTED.sub(" x ", whole.group(1) if whole else text))
    text = re.sub(r"(?<=si[eę]) na(?!\w)", " ", text, flags=re.I)
    if REPORTED.search(text):
        return "the sentence tells what somebody said or wrote" + works
    if EXCEPT.search(text) or AGAINST.search(text) or REJECT.search(text) or WIDE_AGAINST.search(text):
        return "the sentence speaks against the exception, or for the rule" + works
    # "without BD8" is an exception, every other "without" is a no.
    checked = re.sub(r"%s(?:%s)%s\s+(?:(?:the|rule|القاعد[ةه]|la|règle|regla)\s+){0,2}(?=\ue000R)" % (_W, _LETTERS["W"], _E), " ", text, flags=re.I)
    if NOT.search(checked) or LAST.search(checked):
        return NO + works
    if any(found.search(text) for found in (CONDITION, WIDE_IF, HEDGE, PARTLY)):
        return LATER + works
    if OTHER_WISH.search(text):
        return UNCLEAR + works
    if _accepts(text, len(rules) or 1, bool(rules) and not missing):
        return ""
    if missing and names:
        return "the sentence does not name %s%s" % (", ".join(missing), works)
    return "the sentence does not plainly accept an exception%s%s" % (to, works)
