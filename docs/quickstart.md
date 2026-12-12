# SENTIENCE Quickstart

## English

The public `sentience-npc` package is not yet published. From a checked-out
repository, install the package locally:

```bash
pip install .
```

Create a deterministic decision and inspect its audit record in five lines:

```python
from sentience import Brain
brain = Brain(personality="cautious guard")
brain.observe("a player approaches with a sword drawn")
decision = brain.think()
brain.act(decision); print(decision, brain.audit_trail())
```

Or run the interactive terminal demo:

```bash
python -m sentience.demo
```

Enter `a player approaches with a sword drawn`. The demo displays the reasoning,
decision, evidence, and audit trail. The same input produces the same decision;
`act()` records that the application received it, but does not execute game
movement. Replay the terminal capture with `asciinema play docs/media/quickstart.cast`.

## العربية

لم تُنشر حزمة `sentience-npc` للعامة بعد. من نسخة محلية للمستودع، ثبّت الحزمة:

```bash
pip install .
```

أنشئ قرارًا حتميًا وافحص سجل التدقيق في خمسة أسطر:

```python
from sentience import Brain
brain = Brain(personality="cautious guard")
brain.observe("a player approaches with a sword drawn")
decision = brain.think()
brain.act(decision); print(decision, brain.audit_trail())
```

أو شغّل العرض التفاعلي في الطرفية:

```bash
python -m sentience.demo
```

أدخل `a player approaches with a sword drawn`. يعرض المثال التفسير والقرار
والأدلة وسجل التدقيق. يعطي الإدخال نفسه القرار نفسه؛ وتسجل `act()` تسليم
القرار إلى التطبيق دون تنفيذ حركة داخل اللعبة. أعد تشغيل التسجيل بواسطة
`asciinema play docs/media/quickstart.cast`.
