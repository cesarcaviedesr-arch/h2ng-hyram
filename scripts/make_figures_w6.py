import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from pathlib import Path
R=str(Path(__file__).resolve().parents[1])+"/"; OUT=R+"figures/w6/"
G,O,B,GR,INK,INK2,GRID="#5E9B25","#E07B24","#2A78D6","#8A8F86","#2b2b2b","#595959","#e6e6e1"
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":12,"axes.edgecolor":INK2,"axes.labelcolor":INK,
 "xtick.color":INK2,"ytick.color":INK2,"axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,
 "grid.color":GRID,"grid.linewidth":.8,"axes.axisbelow":True,"legend.frameon":False,"savefig.dpi":200,"savefig.bbox":"tight"})
T={"es":dict(gui="Fase 1 — interfaz de HyRAM+ (Laura)",api="Fase 2 — mi flujo en Python",
  q={"heat_flux":"Flujo de calor (kW/m²)","overpressure":"Sobrepresión (kPa)","impulse":"Impulso (kPa·s)","flammable_mass":"Masa inflamable (kg)","lfl_streamline":"Alcance LFL (m)"},
  vars={"leak_diam_m":"Diámetro de fuga\n1–52.5 mm","rel_pres_pa":"Presión\n4–12 bar","dis_coeff":"Coef. de descarga\n0.6–1","rel_angle_deg":"Ángulo de fuga\n0–90°","amb_temp_k":"T ambiente\n−30 a 30 °C","x_h2":"% H₂\n0–20 %","rel_temp_k":"T del gas\n5–20 °C"},
  outs=["Alcance de la nube (LFL)","Distancia a 4.7 kW/m²","Sobrepresión a 10 m"],chg="Cambio respecto al caso base (%)",
  h2x="H₂ en la mezcla (% mol)",dist="Distancia (m)",s1="Alcance de la nube (LFL) — sin ignición",s2="Distancia a 4.7 kW/m² — llama",s3="Largo visible de la llama",
  rng="Rango de mezcla en Canadá",fail="el modelo de llama\nfalla con 50 % H₂",
  air="AIR (muertes / año-persona expuesta)",fch4="Frecuencias de fuga de CH₄",fh2="Frecuencias de fuga de H₂",acc="10⁻⁶ /año — ampliamente aceptable",sum="Verano",win="Invierno",
  fuels=["CH₄","B1 (10 % H₂)","B2 (20 % H₂)","H₂"],
  seedx="AIR de H₂ en verano (muertes / año)",seedy="N.º de corridas",oth="Otras semillas",lau="Semilla de Laura (2.28×10⁻¹⁰)",med="mediana",
  rt="Tiempo por QRA en mi computador (s)",pure="Gas puro\n(CH₄, H₂)",blend="Mezcla\n(B1, B2)",
  mc="500 muestras de Monte Carlo"),
 "en":dict(gui="Phase 1 — HyRAM+ GUI (Laura)",api="Phase 2 — my Python workflow",
  q={"heat_flux":"Heat flux (kW/m²)","overpressure":"Overpressure (kPa)","impulse":"Impulse (kPa·s)","flammable_mass":"Flammable mass (kg)","lfl_streamline":"LFL reach (m)"},
  vars={"leak_diam_m":"Leak diameter\n1–52.5 mm","rel_pres_pa":"Pressure\n4–12 bar","dis_coeff":"Discharge coeff.\n0.6–1","rel_angle_deg":"Release angle\n0–90°","amb_temp_k":"Ambient T\n−30 to 30 °C","x_h2":"H₂ fraction\n0–20 %","rel_temp_k":"Gas T\n5–20 °C"},
  outs=["Flammable cloud reach (LFL)","Distance to 4.7 kW/m²","Overpressure at 10 m"],chg="Change from base case (%)",
  h2x="H₂ in blend (mol %)",dist="Distance (m)",s1="Flammable cloud reach (LFL) — no ignition",s2="Distance to 4.7 kW/m² — jet fire",s3="Visible flame length",
  rng="Canadian blending range",fail="jet-flame model\nfails at 50 % H₂",
  air="AIR (fatalities / exposure-year)",fch4="CH₄ leak frequencies",fh2="H₂ leak frequencies",acc="10⁻⁶ /yr — broadly acceptable",sum="Summer",win="Winter",
  fuels=["CH₄","B1 (10 % H₂)","B2 (20 % H₂)","H₂"],
  seedx="H₂ summer AIR (fatalities / yr)",seedy="No. of runs",oth="Other seeds",lau="Laura's seed (2.28×10⁻¹⁰)",med="median",
  rt="Time per QRA on my computer (s)",pure="Pure gas\n(CH₄, H₂)",blend="Blend\n(B1, B2)",
  mc="500 Monte Carlo samples")}

runs=pd.read_csv(R+"runs/2026-10-27_1834_oat+fact/results.csv")
base=dict(x_h2=0.1,rel_pres_pa=1e6,leak_diam_m=0.02,rel_angle_deg=0,amb_temp_k=288.15,rel_temp_k=288,dis_coeff=1.0)
def oat(v):
    others=[c for c in base if c!=v]
    m=np.all([np.isclose(runs[c],base[c]) for c in others],axis=0)
    g=runs[m].drop_duplicates(v).sort_values(v)
    return g[g.x_h2<=0.2] if v=="x_h2" else g
isb=np.all([np.isclose(runs[c],v) for c,v in base.items()],axis=0); b0=runs[isb].iloc[0]
OUTS=["lfl_streamline_m","dist_4.7kw_m","overp_10m_kpa"]

for L,t in T.items():
    # 1 parity
    d=pd.read_csv(R+"results/phase1/comparison.csv").dropna(subset=["gui"])
    fig,ax=plt.subplots(figsize=(6.2,5.4))
    for (q,c) in zip(["heat_flux","overpressure","impulse","flammable_mass","lfl_streamline"],[B,O,G,"#C9A227",GR]):
        s=d[d.quantity==q]
        if len(s): ax.scatter(s.gui,s.api,s=34,color=c,edgecolor="white",lw=.6,label=f"{t['q'][q]}  n={len(s)}",zorder=3)
    lim=[1e-3,6e2]; ax.plot(lim,lim,color=INK2,lw=1); ax.set(xscale="log",yscale="log",xlim=lim,ylim=lim,xlabel=t["gui"],ylabel=t["api"])
    ax.legend(loc="upper left",fontsize=10); fig.savefig(OUT+f"parity_{L}.png"); plt.close(fig)
    # 2 tornado
    rows=[]
    for v in base:
        g=oat(v); r=[(100*(g[o].min()/b0[o]-1),100*(g[o].max()/b0[o]-1)) for o in OUTS]; rows.append((v,r))
    rows.sort(key=lambda x: -max(abs(a)+abs(bb) for a,bb in x[1]))
    fig,axes=plt.subplots(1,3,figsize=(13,4.6),sharey=True)
    for k,ax in enumerate(axes):
        for i,(v,r) in enumerate(rows):
            lo,hi=r[k]; ax.barh(i,hi,color=O,height=.6); ax.barh(i,lo,color=B,height=.6)
            ax.text(max(hi,0)+4,i,f"{hi:+.0f}%",va="center",fontsize=9,color=INK2); ax.text(min(lo,0)-4,i,f"{lo:+.0f}%",va="center",ha="right",fontsize=9,color=INK2)
        ax.axvline(0,color=INK2,lw=1); ax.set_title(t["outs"][k],fontsize=12); ax.set_xlim(-190,420); ax.grid(axis="y",visible=False)
        ax.set_xlabel(t["chg"],fontsize=10)
    axes[0].set_yticks(range(len(rows))); axes[0].set_yticklabels([t["vars"][v] for v,_ in rows],fontsize=10); axes[0].invert_yaxis()
    fig.tight_layout(); fig.savefig(OUT+f"tornado_{L}.png"); plt.close(fig)
    # 3 h2 fraction
    g=runs[np.all([np.isclose(runs[c],base[c]) for c in base if c!="x_h2"],axis=0)].drop_duplicates("x_h2").sort_values("x_h2")
    g=g[g.x_h2<=0.5]
    fig,ax=plt.subplots(figsize=(7.4,4.6))
    for c,lab,col in [("lfl_streamline_m",t["s1"],B),("dist_4.7kw_m",t["s2"],O),("flame_length_m",t["s3"],G)]:
        s=g.dropna(subset=[c]); ax.plot(100*s.x_h2,s[c],color=col,lw=2.4,marker="o",ms=7,mec="white",label=lab,zorder=3)
        ax.annotate(f"{s[c].iloc[0]:.1f} → {s[c].iloc[-1]:.1f} m",(100*s.x_h2.iloc[-1],s[c].iloc[-1]),xytext=(7,0),textcoords="offset points",va="center",fontsize=10,color=INK2)
    ax.axvspan(-1,20,color="#eef3e6",zorder=0); ax.text(10,4.3,t["rng"],ha="center",fontsize=10,color=G)
    ax.text(50,13.0,t["fail"],ha="center",fontsize=10,color=INK2)
    ax.set(xlabel=t["h2x"],ylabel=t["dist"],xlim=(-1,62),ylim=(4,17.5)); ax.legend(loc="upper center",bbox_to_anchor=(.5,-.15),ncol=2,fontsize=10)
    fig.savefig(OUT+f"h2frac_{L}.png"); plt.close(fig)
    # 4 AIR
    q=pd.read_csv(R+"results/qra/qra_4fuels.csv"); fu=["CH4","B1","B2","H2"]
    fig,axes=plt.subplots(1,2,figsize=(11,4.3),sharey=True)
    for ax,(fs,tt) in zip(axes,[("ch4",t["fch4"]),("h2",t["fh2"])]):
        for j,(se,col,lab) in enumerate([("summer",O,t["sum"]),("winter",B,t["win"])]):
            v=[q[(q.fuel==f)&(q.season==se)&(q.freq_set==fs)].air.iloc[0] for f in fu]
            bars=ax.bar(np.arange(4)+(j-.5)*.38,v,width=.35,color=col,label=lab)
            for bb,val in zip(bars,v): ax.text(bb.get_x()+bb.get_width()/2,val*1.5,f"{val:.1e}",ha="center",fontsize=8,color=INK2,rotation=90)
        ax.axhline(1e-6,color=INK2,lw=1,ls="--"); ax.text(1.5,1.6e-6,t["acc"],ha="center",fontsize=9,color=INK2)
        ax.set(yscale="log",ylim=(1e-11,1e-4),title=tt); ax.set_xticks(range(4)); ax.set_xticklabels(t["fuels"],fontsize=10)
    axes[0].set_ylabel(t["air"],fontsize=11); axes[1].legend(loc="upper right",fontsize=10,ncol=2)
    fig.tight_layout(); fig.savefig(OUT+f"air_{L}.png"); plt.close(fig)
    # 5 seeds
    v=np.load(R+"results/seeds/air_h2_summer_seeds1-100.npy"); bins=np.logspace(-17,-8.5,18)
    fig,ax=plt.subplots(figsize=(6.4,4.2))
    ax.hist(v,bins=bins,color=GR,edgecolor="white",label=t["oth"]); ax.set_xscale("log")
    ax.axvline(2.282e-10,color=O,lw=2.5,label=t["lau"]); ax.axvline(np.median(v),color=G,lw=2,ls="--",label=f"{t['med']} {np.median(v):.1e}")
    ax.set(xlabel=t["seedx"],ylabel=t["seedy"]); ax.legend(loc="upper left",fontsize=9.5); fig.savefig(OUT+f"seeds_{L}.png"); plt.close(fig)
    # 6 runtime
    pure=np.mean([5.5,6.0,6.9,7.3,6.6,6.6,5.8,6.9]); blend=np.mean([112.3,118.0,120.2,120.5,124.7,122.5,116.4,117.7])
    fig,ax=plt.subplots(figsize=(5.6,4.2))
    bars=ax.bar([0,1],[pure,blend],color=[G,O],width=.55)
    for bb,val in zip(bars,[pure,blend]):
        ax.text(bb.get_x()+bb.get_width()/2,val+3,f"{val:.0f} s",ha="center",fontsize=14,fontweight="bold",color=INK)
    ax.set_xticks([0,1]); ax.set_xticklabels([t["pure"],t["blend"]]); ax.set_ylabel(t["rt"]); ax.set_ylim(0,140); ax.grid(axis="x",visible=False)
    fig.savefig(OUT+f"runtime_{L}.png"); plt.close(fig)
print("ok")
