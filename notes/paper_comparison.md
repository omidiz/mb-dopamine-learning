# Paper comparison: arXiv:2611.09930 (A) vs arXiv:2611.14508 (B)

Both are **unreviewed preprints**. Read in full on 2026-12-09.

- **A**: D. F. Asis, "Specific, cumulative and reversible odour learning in a
  whole-brain connectome model of *Drosophila*". arXiv:2611.09930v1
  (https://arxiv.org/abs/2611.09930; v1 dated 29 Sep 2026 on the abs page).
  A newer **v3** (2026-10-18) is on Zenodo: https://doi.org/10.5281/zenodo.23453900.
  Code: https://github.com/AllMites/neuroplasticfly (paper cites release v0.1;
  read at tag v0.3.0, commit 3d0bcd8).
- **B**: Y. Liu, "When Does the Real Wiring Win? Testing connectome
  structure-function claims against unmeasured physiology". arXiv:2611.14508v1
  (https://arxiv.org/abs/2611.14508; 10 Nov 2026). Code, results and
  prediction files are arXiv ancillary files
  (https://arxiv.org/src/2611.14508v1/anc). B also covers head-direction and
  flyvis models; only its mushroom-body (MB) model is compared here.

Citation keys: "A §Methods/Odour" = section "Methods", paragraph "Odour and
punishment"; "B §6.1" = section 6.1; "B App. G" = appendix G; "code:" = file in
the released code. Entries marked **[code]** are not stated in the paper text
and were read from the released code. **n.r.** = not reported.

## 1. Side-by-side modelling choices

| Item | A (whole-brain LIF) | B (MB-only rate model) |
|---|---|---|
| **Question asked** | Can a whole-brain LIF model with plastic KC→MBON synapses learn an odour paired with punishment specifically, cumulatively and reversibly? (A §Introduction, last paragraph) | Do real-vs-null wiring verdicts survive changes of comparison protocol (P1 tuned on real, P2 each tuned, P3 data-constrained)? MB is one of three test circuits (B §1, §3, §6.1). |
| **Connectome** | FlyWire v783, female; cell types from Schlegel et al. 2024; 139,248 neurons (A §Methods/Connectome). Connections with < 5 synapses dropped ("floor 5"); floor 1 tested as a sensitivity check (A Table 1, Table S1). v3 adds MaleCNS v1.0 replication, synapse counts × 0.581 (Zenodo v3 Table S3). | FlyWire v783 synapse counts; annotations `ann.tsv` + `Connectivity_783.parquet` from philshiu/Drosophila_brain_model (B §6.1; anc README). No synapse floor **[code: fly_mb.py `load_mb`]**. KC→MBON rows normalised to total weight 1 per MBON; DAN→MBON rows normalised (B Table 5 note; code `MB.__init__`). |
| **Neurons included** | Whole brain, 139,248 neurons (A §Methods/Connectome). | 685 PNs, 5,177 KCs, 96 MBONs, 323 DANs (PAM 307, PPL1 16) (B §6.1). PN = `ALPN` class; DAN family from cell-type prefix `PAM`/`PPL1` **[code: fly_mb.py]**. |
| **Neuron model** | LIF, parameters of Shiu et al. 2024: rest/reset −52 mV, threshold −45 mV, τm 20 ms, τsyn 5 ms, refractory 2.2 ms, delay 1.8 ms, 0.275 mV per synapse; sign from predicted transmitter (Eckstein et al. 2024); GPU port, dt 0.1 ms (A §Methods/Connectome). | Rate model, no time constants. KCs binary (top-k); MBON = rectified mean KC drive plus 3 iterations of signed MBON–MBON input (gain G_MM 0–1); DAN = rectified US drive plus signed MBON→DAN feedback (gain G_FB 0–1) (B §6.1, Table 5; code `MB.mbon`, `MB.dan`, `cfg_from` MBON_STEPS=3). Signs: ACh +, GABA/Glu − (code `NT_SIGN`). |
| **Odour input** | One ORN class driven with Poisson spikes at 80 Hz for 300 ms: DC2 (20 ORNs) paired, D (31) unpaired, DA1 (126) never paired (A §Methods/Odour; Table 1). Odour reaches KCs through the connectome's AL wiring. | Random binary PN patterns: a fraction PN_FRAC (0.05–0.3, log) of all 685 PNs active per odour; 60 odours; trial-to-trial dropout 0–0.3 (B Table 5; code `make_odors`, `run_sequence`). No ORNs or AL processing. |
| **Authored AL / PN→KC changes** | 44 excitatory AL local neurons' outgoing signs negated (odour PN overlap: Jaccard 0.961 → 0.057); PN→KC weights × 8 (at ×6 the paired shift roughly halves) (A §Methods/Authored components; Table 1; Table S2). | None. KC drive = number of active PN partners ("claw count") (B §6.1; code `KC_RULE="claw"`); graded variant ("norm") tested (B App. F). |
| **KC sparsity** | Emergent from the network: 5.5–8.9% of KCs active per channel; gate values DC2 .060, D .055, DA1 .089; DC2–D KC Jaccard 0.057; no spontaneous KC firing (A §Methods/Odour; Table S2). | Imposed: KC_SPARSITY 0.03–0.15 (log) of KCs active per odour, swept (B Table 5). Imaging-derived overall coding level 12% (B §6.1, App. G). |
| **APL inhibition** | Not discussed in the paper. In the code APL is an ordinary spiking LIF neuron with its connectome synapses (graded/divisive APL options exist, off by default) **[code: `apl_sparsity_sweep.py` docstring; lab notes `docs/superpowers/option-a/kc_excitability_2026-09-20.md` §3 report APL rising 10 → 161 Hz as KC recruitment rises]**. | "APL-like top-k inhibition [Lin et al. 2014]": exactly k KCs active, chosen per subtype with fixed shares (B §6.1; code `MB.kc`). No APL neuron. |
| **KC subtype shares (αβ / α′β′ / γ)** | **n.r.** The paper does not report KC subtypes or the subtype composition of active KCs. (Can be measured from the released per-neuron LIF rates; see §4.) | Cell counts γ 2,489, αβ 1,771, α′β′ 917 (B §6.1). Share of α′β′ among **active** KCs is a swept parameter, 0.02–0.35 (B Table 5); γ and αβ split the rest by cell count (B Table 5 note). Reference point = α′β′ share of all KCs, 0.177 (B §6.1, Fig. 3). Imaging-derived value ≈ 0.44 (≈ 0.37 food odours), from Chan et al. 2026 coding levels ≈ 10% αβ, 30% α′β′, 7% γ (B §6.1, App. G). Variant without subtype excitability (global top-k): realised α′β′ share 4.6% (1.8–8.2%) (B App. F). |
| **DANs and how they are driven** | Punishment: 12 PPL1 DANs driven with Poisson spikes at 100 Hz during the 300 ms paired odour (60 Hz in the closed loop) (A §Methods/Odour; Table 1). Plasticity uses the **mean PPL1 rate pooled over all 12**, applied to every approach-MBON synapse, not routed by compartment (A §Methods/Learning rules). PPL1 types used: PPL101–PPL106 **[code: learn/compartments.json]**. Reward not tested: sugar input recruits 0 of 307 PAM DANs at 0.275 mV and floor 5 (A §Discussion; Zenodo v3 adds 0 of 316 in MaleCNS). | US = +1 drives all PAM, −1 drives all PPL1 (equal drive per DAN in the main model; log-normal spread σ 0–1.5 in App. B), plus signed MBON→DAN feedback (B §6.1, App. B; code `MB.dan`). Dopamine reaching each MBON = row-normalised connectome DAN→MBON map, i.e. **compartment-specific** (B §6.1; code `Ahat @ d`). Both reward and punishment used (random valence per odour). |
| **Which synapses are plastic** | 18,674 KC→MBON connections (floor 5) onto 19 MBON types labelled approach (11 types: MBON09–19) or avoid (8 types: MBON01–07, 21) after Aso et al. 2014b (A Table 1; §Methods/Learning rules; **[code: learn/compartments.json]**). Punishment acts only on approach-MBON synapses (A §Methods/Learning rules). | All KC→MBON synapses onto the 96 MBONs, gated by the dopamine reaching each MBON (B §6.1). MBON valence set by the DAN family dominating its dopamine input (PAM → avoid, PPL1 → approach) (B §6.1; code `valence`). |
| **Plasticity rule** | Specificity/accumulation: depression only, once per paired trial: Δw = −η·e·d·w₀ (e = KC rate, d = mean PPL1 rate, w₀ = connectome weight), η = 5×10⁻⁶ Hz⁻², floor 0.1 w₀, then recovery w += λ(w₀ − w), λ = 0.01 per trial (A §Methods/Learning rules; Table 1). η chosen in a pilot, not swept (A §Methods/Learning rules; v3 adds: 1 of 6 values tried in a walking-fly pilot). Relearning: timing rule after Handler et al. 2019 every 100 ms, odour before/with DA depresses, DA before odour potentiates, weights in [0.1, 1.8] w₀ (A §Methods/Learning rules). | Depression only, multiplicative, once per pairing: W ← W·(1 − η·D·r_KC), clipped at 0; η 0.1–0.9 (log), swept; no recovery and no potentiation (B §6.1, Table 5; code `MB.pair`). One pairing per odour (code `REPS=1`). |
| **Training protocol** | Specificity: 30 training trials (paired DC2 + US, then unpaired D), each 300 ms from rest; probes every 5 trials; arms learn / lesion (rule off) / shuffle (rule reads a random KC) / reversed (D paired); 5 seeds (A §Methods/Specificity test). Accumulation: 30 DC2 trials, 30-trial pause, 30 D trials, no reset (A §Methods/Accumulation test). Relearning: closed loop with NeuroMechFly v2, 4 cycles of 200-tick paired + 200-tick backward blocks (A §Methods/Relearning test). | 60 odours learned in sequence, each paired once with a random valence (±1); after all 60, retention of every odour is tested (B §6.1; code `run_sequence`). 200 Latin-hypercube θ × 10 seeds; 10 instances per null family (B §6.1). |
| **How learning is measured** | Avoidance index = mean avoid-MBON rate − mean approach-MBON rate during a probe; learning = change from baseline probe to last probe (Hz); approach and avoid MBONs also reported separately (A §Methods/Readouts). Relearning: walking speed in test blocks (mm/s) (A §Methods/Readouts). Seeds = noise replicates of one brain; mean ± SD, sign counts, no p-values (A §Methods/Readouts). | Score = final retention accuracy: fraction of the 60 odours whose approach output (Σ valence·MBON rate) moved from naive in the direction of its label after the whole sequence; chance 0.5 (B §6.1; code `run_sequence`). "Plausible" θ = real model's just-learned accuracy ≥ 0.8 (B §6.1; code `mb_analyze.py`). Verdict per θ with δ = 0.03 and ≥ n−1 seeds agreeing (B §3). |
| **Null models / controls** | Rule off (lesion), rule reading randomly reassigned KCs (shuffle), paired odour swapped (reversed), unpaired punishment arm (A §Methods/Specificity, Relearning). No connectome shuffles. | KC identities shuffled; shuffled within subtype; degree-preserving KC→MBON rewiring; degree-preserving PN→KC rewiring; DAN→MBON map mixed across reward/punishment; spatially constrained rewiring; placebo nulls (B §6.1, App. D, §8). |
| **Parameter selection** | Every global constant set once before the learning tests, not tuned on them (A §Introduction; §Methods/Authored components). | Seven parameters swept by Latin hypercube; held-out sweep and predictions written before the run (B Table 5, App. E–G). |

## 2. Main quantitative results

**A** (5 seeds = noise replicates of one brain; mean ± SD)
- Specificity: avoidance index for paired DC2 +11.05 ± 0.20 Hz (5/5 seeds);
  unpaired D +1.43 Hz; never-paired DA1 +0.56 Hz; rule off −0.73 Hz; shuffled
  KCs +0.54 Hz (4.9% of learning); reversed arm D +11.29 ± 0.21 Hz, DC2
  +1.74 Hz (A §Results; Fig. 2a).
- Whole effect at approach MBONs: 11.3 → 0.3 Hz; avoid MBONs 0.215 → 0.311 Hz
  (A §Results; Fig. 2b). At floor 1 the paired shift is 2.1–2.7× larger
  (+29.25 Hz) and avoid MBONs rise +4.2 Hz (A Table S1).
- Accumulation: DC2 +10.96 ± 0.27 Hz, then D on the trained brain
  +9.66 ± 0.45 Hz = 85.5% of naive (+11.29); DC2 kept 88% (A §Results; Fig. 3).
  The direction of the interference comparison flips at floor 1 (A Table S1)
  and in MaleCNS (Zenodo v3 Table S3).
- Relearning (closed loop, timing rule): 4/4 cycles, speed returns to
  2.07–2.10 mm/s after each backward block (naive 2.14); depression-only rule
  stuck after one cycle (≤ 0.32 mm/s) (A §Results; Fig. 4a). Closed-loop code
  not released (A §Code and data availability).
- Gain 6 instead of 8: paired shift +5.10 Hz (seed 0) (A Table S2).
- MaleCNS (Zenodo v3 Table S3): paired DC2 shift +12.8 Hz (n = 5).

**B** (MB part)
- Dopamine-family segregation helps under every protocol: P1 +0.22, P2 +0.40,
  P3 +0.22 (B §6.1; Fig. 2a).
- KC→MBON wiring vs cross-subtype identity shuffle: P1 +0.091 [0.068, 0.115],
  P2 +0.093 [0.045, 0.131], **P3 −0.092 [−0.138, −0.052]**; rewiring null
  +0.098, +0.103, −0.069 (B §6.1). Held-out: P1 +0.120, P3 −0.070 (B App. E,
  Table 9).
- The verdict is decided by the α′β′ share of active KCs: Spearman ρ −0.88
  (shuffle) / −0.87 (rewiring), Sobol first-order 0.88–0.89 (B §6.1, Fig. 3).
  Real-model learning falls with α′β′ share (ρ = −0.64); only 26 of 105 θ
  above 0.177 meet the learning criterion (B §6.1).
- At imaging-derived α′β′ shares 0.34–0.50: real retention 0.512
  [0.505, 0.519] (chance 0.5), learning criterion met in 1 of 120 θ; identity
  shuffle 0.579 (34% of θ learn), rewiring 0.553 (28%) (B App. G; Fig. 4a).
- Without subtype-specific excitability (global top-k) the realised α′β′
  share is 4.6% and the real wiring wins under every protocol (P1 +0.19)
  (B App. F, Table 10).

## 3. Versions, comments and responses (checked 2026-12-09)

- **A**: arXiv shows v1 only. Zenodo has v1 (2026-09-28), v2 (2026-09-29) and
  **v3 (2026-10-18)**. v3 differs from arXiv v1 by (sentence diff of the two
  PDFs): (i) more detail on how η was chosen; (ii) a check that restores all
  inputs to PAM neurons (sugar still drives none); (iii) a replication on the
  MaleCNS v1.0 connectome (Table S3): specificity holds, the direction of the
  interference cost reverses, reward DANs still silent. Code moved from v0.1
  (cited) to v0.3.0 (current tag).
- **A's author follow-up** (Zenodo, not arXiv, unreviewed): "Is it the neuron
  or the wiring? Swapping spiking for rate neurons in a whole-brain model of
  the fly", https://doi.org/10.5281/zenodo.23120920 (2026-10-03). Abstract:
  odour learning and accumulation survive a LIF → rate swap; one training
  block lowers approach-MBON output by 13% (rate) vs 40% (LIF). Only the
  abstract has been read so far.
- **B**: arXiv v1 only; ancillary files only (no external repository).
- **Cross-citation**: B does not cite A, and A predates B. Neither is a
  response to the other.
- **Comments / responses**: none found. arXiv API search for either ID: no
  hits. Web search: only the papers themselves and an aggregator listing of B.
  Semantic Scholar citation lookup was refused (HTTP 429, rate limit), so
  citing works there were **not** checked.

## 4. Where the two disagree, and what is not yet comparable

1. **Different claims, different models.** A shows that one punished odour
   is learned specifically in a whole-brain spiking model. B's MB claim is
   that its MB rate model learns a 60-odour sequence mostly when few active
   KCs are α′β′ (learning falls with the share, ρ = −0.64), and fails (retention ≈ chance) at the α′β′ share it derives from
   imaging (≈ 0.44). B never runs A's model and A never sweeps KC subtype
   composition.
2. **Candidate deciding assumptions** (to go into the assumption matrix in
   `notes/decisions.md` and be tested one at a time):
   - α′β′ share of active KCs: imposed in B; emergent and **unreported** in A.
   - Task load: 1 paired odour over 30 trials (A) vs 60 odours × 1 pairing
     with random valence, tested after the whole sequence (B).
   - Dopamine routing: pooled PPL1 rate onto all approach MBONs (A) vs
     compartment-specific DAN→MBON map, both families (B).
   - Plasticity: η·e·d·w₀ with floor and recovery λ (A) vs multiplicative
     W(1 − ηDr) with no recovery (B); η fixed (A) vs swept (B).
   - Readout: MBON-rate avoidance index change (A) vs sign of approach change
     per odour (B).
   - KC code: emergent from ORN→AL→PN→KC with authored AL sign flip and
     PN→KC ×8 (A) vs top-k claw count on random PN patterns (B).
   - Synapse floor 5, no normalisation (A) vs all synapses, row-normalised (B).
   - Neuron model: spiking LIF whole brain (A) vs rate MB-only (B).
3. **First bridging measurement (no new simulation needed):** A's repository
   ships per-neuron LIF firing rates for 53 single-glomerulus odours × 5 seeds
   in its canonical regime (`results/rate_chunk0/lif_ref.npz`, regime `eln8`,
   40 Hz drive, 300 ms on; neuron index = sorted root_id). Mapping indices to
   KC subtypes with the FlyWire annotations gives the α′β′ share of active KCs
   in A's model. Note: those runs use 40 Hz, not the 80 Hz of A's learning
   tests. If the share is low (like B's no-subtype-excitability variant,
   ≈ 5%), A sits in the regime where B's model also learns.
4. **Not yet verified**: the imaging coding levels (Chan et al. 2026, Cell
   Reports) behind B's 0.44, and the α′β′ excitability claim (Inada et al.
   2017). Both must be opened before they are relied on.
