# HEY JINI — Master rules for agents working in this repo

1. **Branding layer alag hai.** Naam, logo, rang, awaaz sirf `branding/`
   aur `i18n/` se badlo. Upstream code me branding ghusana mana hai —
   update merge aasan rehna chahiye.
2. **Package naam mat badlo.** `ai.antigem` Termux package rewriting ki
   lambai par chalta hai; rename = Linux packages tootenge.
3. **Hinglish default hai.** Har user-facing string pehle Hinglish me,
   phir baaki bhashaen `i18n/` me. Nayi bhasha = ek file.
4. **Approval logic:** auto = padhna/khojna/code/build/test/draft.
   1-tap sirf delete, git push, paisa, message bhejna, system change.
   Har auto kaam ka log; undo jahan mumkin.
5. **Phase gate:** har phase ke baad build verify, tabhi aage. Toolchain
   upgrade hamesha alag step me, kabhi merge ke saath nahi.
6. **Repo private hai.** Public distribution, licence daava ya white-label
   bina malik ke faisle ke kabhi nahi (Andee Part A shartein).
7. **Secrets kabhi repo me nahi.** Keys Private Space / secure storage me.
