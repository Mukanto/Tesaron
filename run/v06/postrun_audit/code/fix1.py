p = "E:/Independent/tasks/tesaron_v06_postrun/out/PART1.md"; t = open(p, encoding="utf-8").read()
def rep(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:60]); t = t.replace(a, b)
rep("Dev draws: mean AUC_OC = 0.880 in every arm.", "Dev draws: mean AUC_OC = 0.88 in every arm.")
rep("and the max over reporters lifts them. The text names the max", "and the max over reporters lifts them. For negative claims the same rate works the other way: the wrong ones have more reporters. The text names the max")
rep("Dev draws: mean reporters per claim 4.64 (POS correct) against 1.02 (POS wrong). AUC_OR of L is 0.904 for POS claims alone and 0.508 (chance) for NEG claims alone, which are 68% of all OR claims (6,182 of 9,145). With equal reporting rates the POS advantage would shrink; the verdict sentence \"ordered reference-correct above reference-incorrect claims of the same component\" would then rest on OC still more.",
    "Dev draws: mean reporters per claim 4.64 (POS correct) against 1.02 (POS wrong), and 1.08 (NEG correct) against 1.74 (NEG wrong). With **random** degrees AUC_OR is already 0.841 for POS claims alone and 0.398 for NEG claims alone; with L it is 0.904 and 0.508. So L brings the NEG claims, 68% of all OR claims (6,182 of 9,145), only up to chance. A reader of \"AUC_OR 0.64\" cannot see that it is a mixture of 0.90 and 0.51.")
rep("The full test suite was not run.", "Of the test suite I ran the 14 modules of the verdict path (h1, auc, universe, scores, folds,\n  indep core and boundary, attempts, bootstrap, seeds, boundary, report, h2, h3): 248 tests, all pass. The rest was not run.")
open(p, "w", encoding="utf-8", newline="\n").write(t)
