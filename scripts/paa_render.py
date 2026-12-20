"""Render only the reconciled aggregates supplied by the builder."""
from itertools import product
from build_paa_bundle import (A, B, M1, M3, M4, M6, B1, B2, B4, NO, OOD, AUG,
                              NAMES, MODES, CLEAN, SHIFT, VIS, DEG, NA, MET,idx)
SC = dict(clean="Clean",blur="Blur",dark="Dark",occlusion="Occlusion",
          cam_dropout="Outage",imu_degraded="IMU noise")
ORDER = (M6,NO,OOD,AUG,B1,M1)
LABELS = ["Recall","FPR","AP"]


def fmt(v,scale=100,sign=False):
    if v==NA:
        return NA
    return format(v*scale,"+.3f" if sign else ".3f")


def ci(r,m,interval_only=False):
    vals = [r.get("delta_"+m+x,NA) for x in ("","_low","_high")]
    if NA in vals:
        return NA
    return ("" if interval_only else fmt(vals[0],sign=True)+" ")+f"[{fmt(vals[1])}, {fmt(vals[2])}]"


def index(data):
    return idx(data["rows"],("mode","scenario","protocol","alpha","model"))


def md(lines,header,rows):
    def line(values):
        return "| "+" | ".join(map(str,values))+" |"
    lines.extend(["",line(header),line(["---"]+["---:"]*(len(header)-1))])
    lines.extend(line(r) for r in rows)
    lines.append("")


def shuffle_rows(data):
    records = idx(data["shuffle"],("mode","scenario","protocol","alpha","model","how","seed"))
    for s,k,how in product(("clean",DEG),(M6,NO,B1),("global","within_class")):
        p = SHIFT if s==DEG else CLEAN
        yield SC[s],NAMES[k],how.replace("_"," "),records.get((B,s,p,.02,k,how,"mean"),{})


def diagnosis(data):
    ix=index(data)
    lines=["# QAF-SV v3.1 | Internal SynSHRP2 diagnosis","",
           "The study reuses the earlier cohort. M1 remains the default. PDF v1 stays on HOLD. "
           "The v3 confounding block stands. No new evaluation was performed.","",
           "## Registered endpoints","",
           "Mode B uses all four frames. Mode A uses Prior and Start. Both retain the full IMU window. "
           "All decisions use Mode B at nominal 2%. Values are equal-fold means in percent. "
           "Differences and paired 95% cluster bootstrap intervals use percentage points (pp). "
           "The decision comparisons used unrounded fractions. The CSV includes all contrasts "
           "as M6 minus the named model. N/A identifies a missing or inapplicable comparison. "
           "Self contrasts and descriptive settings have no decision."]
    md(lines,["Endpoint","Verified verdict"],data["gate"].items())
    lines.extend(["## Clean and blur | cal_clean","",
                  "For recall and AP, compare the lower confidence limit with −0.5 pp. "
                  "For FPR, compare the point change with +0.25 pp."])
    rows=[]
    for s,m in product(VIS[:2],MET):
        r=ix[B,s,CLEAN,.02,M1]
        field="delta_"+m
        rows.append([SC[s],m.upper(),fmt(r["candidate_"+m]),fmt(r[m]),ci(r,m),
                     fmt(r[field if m=="fpr" else field+"_low"],sign=True),
                     "≤ +0.250" if m=="fpr" else "≥ −0.500",r[m+"_check"]])
    md(lines,["Input","Metric","M6","M1","Δ [95% CI]","Tested value","Rule","Result"],rows)
    if all(r[-1]!=NA for r in rows):
        failures = [r[0]+" "+r[1] for r in rows if r[-1]=="FAIL"]
        lines.append("Failed checks include "+", ".join(failures)+". All other listed checks pass." if failures
                     else "All listed checks pass.")
    md(lines,["Input","Metric"]+[NAMES[k] for k in ORDER],
       ([SC[s],m.upper()]+[fmt(ix[B,s,CLEAN,.02,k][m]) for k in ORDER] for s,m in product(VIS[:2],MET)))
    lines.extend(["Recall remains below M1 on both inputs after removing jitter or the additional OOD fallback. "
                  "The clean-only training variant is closer to M1 on clean and exceeds it on blur. "
                  "These are associations across fitted variants. They cannot establish a causal mechanism. "
                  "The lock has no no-augmentation versus M1 interval.","",
                  "## Other registered contrasts","",
                  "IMU noise uses cal_shifted. Superiority requires a positive recall lower bound, "
                  "ΔFPR ≤ +0.250 pp and absolute FPR ≤ 2.500%. B1 supplies context. Occlusion uses "
                  "cal_clean and requires ΔFPR < 0, ΔRecall ≥ −2 pp and ΔAP ≥ 0."])
    rows=[]
    for s,p,k in [(DEG,SHIFT,k) for k in (NO,M1,M4,B1)]+[("occlusion",CLEAN,B1)]:
        r=ix[B,s,p,.02,k]
        rows.append([SC[s],NAMES[k],*[ci(r,m) for m in MET],fmt(r["candidate_fpr"]),r["verdict"]])
    md(lines,["Input","Reference","ΔRecall [CI]","ΔFPR [CI]","ΔAP [CI]","M6 FPR","Result"],rows)
    md(lines,["Outage · cal_clean","Different decisions vs M1","Decision"],
       ([NAMES[k],ix[B,"cam_dropout",CLEAN,.02,k]["mismatch_count"],
         ix[B,"cam_dropout",CLEAN,.02,k]["verdict"]] for k in (M6,NO,OOD,AUG,B1)))
    lines.extend(["Only the two registered M6 variants have a dropout decision gate. "
                  "Baseline mismatch counts are absent from routing_test.csv.","","## Video shuffle | descriptive only","",
                  "Mode B, nominal 2%. Clean uses cal_clean. IMU noise uses cal_shifted. "
                  "Matched minus shuffled changes average three seeds within paired cluster draws. "
                  "The full register below separates all modes, protocols, levels and seeds."])
    md(lines,["Input","Model","Shuffle","ΔRecall [CI]","ΔFPR [CI]","ΔAP [CI]"],
       ([s,k,h,*[ci(r,m) for m in MET]] for s,k,h,r in shuffle_rows(data)))
    lines.extend(["M6 loses recall under global shuffling. Within-class intervals for M6 recall include zero "
                  "in both settings. The global result alone cannot establish event-specific matching.","",
                  "## Model key"])
    md(lines,["Short label","Locked identifier"],([v,k] for k,v in NAMES.items()))
    lines.extend(["## Scenario register","",
                  "Each cell lists recall / realized FPR / AP (%). Each protocol has its own thresholds."])
    for mode,p,alpha in product(MODES,(CLEAN,SHIFT),(.02,.01,.05)):
        lines.append(f"### Mode {MODES[mode]} · {p} · {alpha:.0%}")
        md(lines,["Model"]+[SC[s] for s in (*VIS,DEG)],
           ([NAMES[k]]+[" / ".join(fmt(ix[mode,s,p,alpha,k][m]) for m in MET)
                         for s in (*VIS,DEG)] for k in NAMES))
    lines.extend(["## Full descriptive shuffle register","",
                  "Point estimates list recall / FPR / AP in percent. All contrasts use matched minus shuffled."])
    for mode,p in product(MODES,(CLEAN,SHIFT)):
        lines.append(f"### Mode {MODES[mode]} · {p}")
        md(lines,["Level","Input","Model","Scope","Seed","Matched","Shuffled","ΔRecall [CI]","ΔFPR [CI]","ΔAP [CI]"],
           ([f"{r['alpha']:.0%}",SC[r["scenario"]],NAMES[r["model"]],r["how"],r["seed"],
             *[" / ".join(fmt(r[key+"_"+m]) for m in MET) for key in ("matched","shuffled")],
             *[ci(r,m) for m in MET]] for r in data["shuffle"] if r["mode"]==mode and r["protocol"]==p))
    return "\n".join(lines)+"\n"


def tex(title,label,header,rows,note,left=1):
    def row(items):
        return " & ".join(str(x).replace("_",r"\_") for x in items)+r" \\"
    return "\n".join([r"\begin{table*}[t]",r"\centering\small",r"\caption{"+title+"}",
                      r"\label{tab:paa-"+label+"}",r"\setlength{\tabcolsep}{3.5pt}",
                      r"\resizebox{\linewidth}{!}{%",r"\begin{tabular}{@{}"+"l"*left+"r"*(len(header)-left)+"@{}}",
                      r"\toprule",row(header),r"\midrule",*(row(x) for x in rows),
                      r"\bottomrule",r"\end{tabular}}",r"\par\smallskip",
                      r"\begin{minipage}{\linewidth}\footnotesize "+note+r"\end{minipage}",
                      r"\end{table*}",""])


def tables(data):
    ix=index(data)
    out={}
    rows=[]
    for k in NAMES:
        if k==M3:
            continue
        r=ix[B,DEG,SHIFT,.02,k]
        rows.append([NAMES[k],*[fmt(r[m]) for m in MET],
                     *[ci(ix[B,DEG,SHIFT,.02,ref],"recall") if k==M6 else NA for ref in (M1,NO)]])
    out["tab1_imu_degraded_ablation.tex"]=tex(
        r"Degraded IMU, Mode B, shifted calibration at nominal 2\%.","noise",
        ["Model",*LABELS,r"$\Delta R$ vs M1 [95\% CI]",r"$\Delta R$ vs No qI [95\% CI]"],rows,
        r"Points are percentages. Recall differences use percentage points and paired scene-cluster intervals. "
        r"N/A denotes an unrecorded pair or self comparison. Only M6 contrasts were archived. "
        r"M6 is QREF jitter. No qI omits jitter, No OOD disables the extra fallback and No aug. uses clean training only.")
    # Preserve the full FPR and AP intervals without compressing the nine-row comparison.
    extra=[]
    for k in (M1,NO):
        r=ix[B,DEG,SHIFT,.02,k]
        extra.append("M6 versus "+NAMES[k]+r", $\Delta$FPR "+ci(r,"fpr")+r", $\Delta$AP "+ci(r,"ap")+".")
    out["tab1_imu_degraded_ablation.tex"]=out["tab1_imu_degraded_ablation.tex"].replace(
        r"\end{minipage}"," "+" ".join(extra)+r"\end{minipage}")
    rows=[]
    for s,k in product(VIS,(M1,B1,NO,M6,OOD)):
        r=ix[B,s,CLEAN,.02,k]
        rows.append([SC[s],NAMES[k],*[fmt(r[m]) for m in MET],r["mismatch_count"] if s=="cam_dropout" else "--"])
    out["tab2_visual_corruptions_and_clean.tex"]=tex(
        r"Visual conditions, Mode B, clean calibration at nominal 2\%.","corruptions",
        ["Condition","Model",*LABELS,"Outage errors"],rows,
        r"Metrics are percentages. Outage errors count decisions differing from M1. N/A denotes a baseline "
        r"without a recorded mismatch count. A dash indicates a condition with the camera available.",2)
    out["tab3_qi_component_diagnostics.tex"]=tex(
        r"Retrospective $q_I$ component diagnostics on train and tune splits of v3.","diagnostics",
        ["Components","Folds passed","Max. gap","Min. separation"],
        [[r["subset"].replace("+"," + "),r["folds_passed"],fmt(r["worst_fold_gap"],1),
          fmt(r["worst_fold_sep"],1)] for r in data["qi"]],
        r"Fractions use the original scale. Each fold requires gap $\leq 0.05$ and separation $\geq 0.15$. "
        r"Jitter selection was exploratory.")
    out["tab4_video_shuffle_descriptive.tex"]=tex(
        r"Matched minus shuffled video, Mode B at nominal 2\%.","shuffle",
        ["Input","Model","Shuffle",r"$\Delta$Recall",r"$\Delta$FPR",r"$\Delta$AP"],
        [[s,k,h,*[ci(r,m) for m in MET]] for s,k,h,r in shuffle_rows(data)],
        r"Percentage points with paired 95\% cluster intervals. Descriptive three-seed means. "
        r"Clean uses clean calibration. IMU noise uses shifted calibration.",3)
    out["tab5_cpu_latency_v22.tex"]=tex(
        "Historical v2.2 server CPU microbenchmark by branch (ms per event).","timing",
        ["Mode","Branch","Runs","p50","p95","p99"],
        [[MODES[r["mode"]], r["branch"].replace("_"," "),int(r["n"]),*[fmt(r[m],1) for m in ("p50","p95","p99")]]
         for r in data["latency"]],
        r"Synthetic $640\times480$ JPEGs and \texttt{MobileNetV3-Small(weights=None)}. "
        r"Q5 real-JPEG camera-branch timing is pending. These data describe only the v2.2 workload.",2)
    return out


def figures(data,folder):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MultipleLocator
    import numpy as np
    folder.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size":9,"font.family":"DejaVu Sans","pdf.fonttype":42,
                         "axes.spines.right":False,"axes.spines.top":False,
                         "axes.spines.left":False,"axes.edgecolor":"#78909c",
                         "axes.labelcolor":"#203448","text.color":"#203448",
                         "xtick.color":"#203448","ytick.color":"#203448"})
    blue,orange,green,ink="#0072B2","#C54E00","#008560","#203448"
    ix=index(data)

    def save(fig,name):
        fig.savefig(folder/(name+".pdf"),metadata={"CreationDate":None,"ModDate":None})
        fig.savefig(folder/(name+".png"),dpi=300)
        plt.close(fig)

    def title(fig,a,b):
        fig.text(.025,.93,a,weight="bold",fontsize=12)
        fig.text(.025,.87,b,fontsize=9)

    fig=plt.figure(figsize=(8,4.35))
    title(fig,"Recall differences under simulated IMU degradation",
          "Mode B   /   Shifted calibration   /   Nominal 2%   /   M6 minus each comparator")
    ax=fig.add_axes([.215,.175,.395,.59])
    ax.axvline(0,color=ink,linewidth=1,linestyle="--")
    kk=(NO,M1,M4,B1,B2,B4,M3,OOD,AUG)
    ax.set(yticks=range(len(kk)),yticklabels=[NAMES[k] for k in kk],ylim=(len(kk)-.5,-.5))
    ax.tick_params(axis="y",length=0,pad=9)
    ax.grid(axis="x",alpha=.22)
    ax.set_xlabel("Δ recall (percentage points)")
    ax.xaxis.set_major_locator(MultipleLocator(10))
    tr=ax.get_yaxis_transform()
    for x,label in [(-.05,"Comparator"),(1.15,"Recall"),(1.34,"FPR"),(1.94,"Δ [95% CI]")]:
        ax.text(x,-.88,label,ha="right",weight="bold",transform=tr,fontsize=8)
    for i,k in enumerate(kk):
        r=ix[B,DEG,SHIFT,.02,k]
        color=orange if k==NO else blue
        val,lo,hi=[r["delta_recall"+f] for f in ("","_low","_high")]
        if NA not in (val,lo,hi):
            ax.plot([100*lo,100*hi],[i,i],color=color,lw=1.6)
            ax.scatter([100*val],[i],color=color,marker="D" if k==NO else "o",s=26,zorder=3)
        for x,t in [(1.15,fmt(r["recall"])),(1.34,fmt(r["fpr"])),(1.94,ci(r,"recall"))]:
            ax.text(x,i,t,va="center",ha="right",fontsize=7.8,transform=tr)
    row=ix[B,DEG,SHIFT,.02,M6]
    fig.text(.025,.026,f"M6 reference    Recall {fmt(row['recall'])}%    FPR {fmt(row['fpr'])}%      ·      "
             "Intervals use paired scene-cluster draws.",fontsize=8)
    save(fig,"fig1_imu_degraded_delta_forest")
    fig,axes=plt.subplots(1,2,figsize=(8,4.35))
    fig.subplots_adjust(left=.115,bottom=.2,right=.965,top=.79,wspace=.38)
    title(fig,"Visual corruption and camera loss","Mode B   /   Clean calibration   /   Nominal 2%")
    for ax,m,label in zip(axes,("recall","fpr"),("Recall (%)","Realized FPR (%)")):
        for i,(k,c,mark) in enumerate(((M1,ink,"o"),(B1,green,"^"),(NO,orange,"s"),(M6,blue,"D"))):
            vals=[ix[B,s,CLEAN,.02,k][m] for s in VIS]
            ax.scatter([100*v if v!=NA else np.nan for v in vals],np.arange(5)+(i-1.5)*.165,
                       label=NAMES[k],color=c,marker=mark,s=28)
        ax.set(yticks=np.arange(5),yticklabels=[SC[s] for s in VIS],ylim=(4.55,-.55),xlabel=label)
        ax.tick_params(axis="y",length=0,pad=5)
        ax.grid(axis="x",alpha=.2)
        for j in range(4):
            ax.axhline(j+.5,lw=.45,color="#CFD8DC")
    axes[1].axvline(2,color=ink,lw=1,ls="--")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="lower center",ncols=4,frameon=False)
    save(fig,"fig2_corruption_robustness_profile")
    fig=plt.figure(figsize=(7.6,4.4))
    title(fig,"Screening seven IMU quality proxies","v3 train and tune   /   Five folds   /   Dashed lines mark the two limits")
    ax=fig.add_axes([.105,.16,.51,.6])
    ax.set(xlim=(0,.15),ylim=(-.22,1.04),xlabel="Maximum class gap",ylabel="Minimum separation")
    gap,sep=data["limits"]["max_gap"],data["limits"]["min_sep"]
    ax.fill_between([0,gap],sep,1.04,color="#E0F3EC")
    ax.axvline(gap,ls="--",lw=1,color=ink)
    ax.axhline(sep,ls="--",lw=1,color=ink)
    ax.text(.004,.23,"Eligible",fontsize=8,color=green)
    ax.grid(alpha=.12)
    fig.text(.657,.755,"Components",weight="bold",fontsize=8)
    fig.text(.97,.755,"Passed",weight="bold",fontsize=8,ha="right")
    for i,r in enumerate(data["qi"]):
        color=green if r["all_5_folds_pass"] else blue
        x,y=r["worst_fold_gap"],r["worst_fold_sep"]
        ax.scatter(x,y,color=color,marker="D" if r["all_5_folds_pass"] else "o",s=22)
        dx,dy=[(-7,-13),(5,-12),(-2,8),(0,8),(-2,8),(-9,7),(-3,-15)][i]
        ax.annotate(str(i+1),(x,y),xytext=(dx,dy),textcoords="offset points",weight="bold",fontsize=8)
        name=r["subset"].replace("kin_res","residual").replace("+"," + ")
        fig.text(.65,.682-.079*i,f"{i+1}   {name}",fontsize=8,color=color)
        fig.text(.97,.682-.079*i,f"{r['folds_passed']}/5",fontsize=8,ha="right")
    fig.text(.65,.08,"Residual = kinematic residual",fontsize=8)
    save(fig,"fig3_qi_confounding_diagnostic")
