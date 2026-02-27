# Flexible PCA-Architektur - Funktioniert mit 1-4 Chips

**Anforderung:** PCA muss mit 1, 2, 3 oder 4 Chips funktionieren
**Kritisch:** Batch-Effect-Detection nur möglich wenn ALLE Samples zusammen analysiert werden

---

## Adaptive PCA-Strategie

### Prinzip: "Immer alle verfügbaren Samples zusammen"

```python
def run_pca_analysis(samples):
    """
    PCA funktioniert immer, unabhängig von Chip-Anzahl

    Args:
        samples: Alle verfügbaren Samples (24, 48, 72 oder 96)

    Returns:
        PCA-Ergebnisse mit Batch-Effect-Information
    """
    n_samples = len(samples)

    # PCA benötigt mindestens 2 Samples
    if n_samples < 2:
        return {"error": "Need at least 2 samples for PCA"}

    # Number of components: min(n_samples, n_features, 5)
    n_components = min(n_samples - 1, 5000, 5)

    # Run PCA on ALL samples together
    pca = PCA(n_components=n_components)
    pca_result = pca.fit_transform(all_samples_data)

    # Interpret results based on number of chips
    if n_chips == 1:
        # Within-chip variability only
        # PC1: Technical noise or biological variability
        interpretation = "single_chip_variability"

    elif n_chips >= 2:
        # Inter-chip + within-chip variability
        # PC1: Possible batch effect between chips
        # High PC1 variance → chips are different
        interpretation = "batch_effect_detection"

        if explained_variance[0] > 0.3:
            warning = "Strong batch effect detected between chips!"

    return {
        "components": pca_result,
        "explained_variance": explained_variance,
        "n_samples": n_samples,
        "n_chips": n_chips,
        "interpretation": interpretation
    }
```

---

## Implementierung: Flexible Pipeline

### Schritt 1: Chip-Erkennung (automatisch anpassend)

```python
from chip_detector import ChipDetector

detector = ChipDetector()
chips = detector.detect_chips('/data/idats')

n_chips = len(chips)
n_samples = sum(len(chip['samples']) for chip in chips.values())

print(f"Detected: {n_chips} chip(s), {n_samples} samples")

# Beispiel-Outputs:
# → 1 chip:  24 samples
# → 2 chips: 48 samples
# → 3 chips: 72 samples
# → 4 chips: 96 samples
```

### Schritt 2: Processing-Strategie (adaptive)

```python
def choose_processing_strategy(n_chips, n_samples):
    """
    Wählt optimale Verarbeitungsstrategie
    """
    if n_chips == 1:
        # Single chip: Sequential processing ist OK
        return "sequential"

    elif n_chips >= 2:
        # Multi-chip: Parallel wenn möglich
        if n_chips <= 4:
            return "parallel"
        else:
            # Too many chips → sequential batches
            return "batched"
```

**Strategie-Implementierung:**

#### A) Sequential (1 Chip)
```python
# Simple sequential processing
run_full_pipeline(
    idat_dir='/data/idats/chip1',
    mode=3  # Full diagnostics including PCA
)

# PCA wird auf 24 Samples durchgeführt
# Interpretation: Within-chip variability
```

#### B) Parallel (2-4 Chips)
```python
# Parallel processing with merged diagnostics
processes = []
for chip_id, chip_data in chips.items():
    proc = run_chip_analysis(
        chip_id=chip_id,
        idat_dir=chip_data['idat_dir'],
        mode=1,  # Skip diagnostics
        output_dir=f'/data/output/{chip_id}'
    )
    processes.append(proc)

# Wait for all chips
for proc in processes:
    proc.wait()

# Merged diagnostics with PCA on ALL samples
run_merged_diagnostics(
    chip_results=[f'/data/output/{cid}/snp_results.csv' for cid in chips.keys()],
    output_dir='/data/output/merged',
    n_chips=len(chips)  # Pass chip count for interpretation
)

# PCA wird auf 48/72/96 Samples durchgeführt
# Interpretation: Batch-effect detection between chips
```

---

## PCA-Implementation mit Chip-Count-Aware-Logic

### comprehensive_snp_diagnostics.py - Enhanced Version

```python
def _batch_pca_analysis(self, df, n_chips=None):
    """
    PCA analysis - funktioniert mit 1-4 Chips

    Args:
        df: SNP results DataFrame
        n_chips: Number of chips (for interpretation)
    """
    try:
        from sklearn.decomposition import PCA
        import numpy as np

        # Get samples
        samples = df['sample'].unique()
        n_samples = len(samples)

        # Minimum validation
        if n_samples < 2:
            logger.warning(f"  Not enough samples for PCA (need >= 2, have {n_samples})")
            self.results['batch_effects']['pca'] = {
                'error': 'Insufficient samples',
                'n_samples': n_samples
            }
            return

        # Auto-detect chip count if not provided
        if n_chips is None:
            # Try to infer from sample names or serial numbers
            serials = df['sample'].str.extract(r'(\d{12})_').dropna()[0].unique()
            n_chips = len(serials) if len(serials) > 0 else 1

        logger.info(f"  [DIAGNOSTICS] PCA Analysis Configuration:")
        logger.info(f"    Samples: {n_samples}")
        logger.info(f"    Chips: {n_chips}")
        logger.info(f"    Analysis type: {'Multi-chip batch detection' if n_chips > 1 else 'Single-chip variability'}")

        # Probe sampling (5k max)
        all_probes = df['probe_id'].unique()
        n_probes = len(all_probes)
        max_probes = min(5000, n_probes)

        if n_probes > max_probes:
            logger.info(f"  Sampling {max_probes:,} probes from {n_probes:,}...")
            selected_probes = np.random.choice(all_probes, size=max_probes, replace=False)
            df_pca = df[df['probe_id'].isin(selected_probes)].copy()
        else:
            logger.info(f"  Using all {n_probes:,} probes...")
            df_pca = df.copy()

        # Create sample × probe matrix
        pivot = df_pca.pivot_table(
            index='sample',
            columns='probe_id',
            values='beta',
            aggfunc='mean'
        )

        # NaN handling
        pivot = pivot.fillna(pivot.mean(axis=0))
        pivot = pivot.fillna(0.5)

        # Remove constant probes
        probe_std = pivot.std(axis=0)
        constant_probes = (probe_std == 0) | probe_std.isna()
        if constant_probes.any():
            n_constant = constant_probes.sum()
            logger.info(f"  Removing {n_constant} constant probes...")
            pivot = pivot.loc[:, ~constant_probes]

        # Final validation
        if pivot.shape[1] == 0:
            logger.warning("  No variable probes remaining after filtering")
            self.results['batch_effects']['pca'] = {'error': 'No variable probes'}
            return

        # Z-transform
        pivot_zscore = (pivot - pivot.mean(axis=0)) / pivot.std(axis=0)
        pivot_zscore = pivot_zscore.fillna(0)

        # Determine number of components
        # For 1 chip (24 samples): Use 5 components
        # For 2+ chips: Use min(n_samples-1, 10)
        if n_chips == 1:
            n_components = min(n_samples - 1, 5)
        else:
            n_components = min(n_samples - 1, 10)  # More components for multi-chip

        logger.info(f"  Running PCA with {n_components} components...")

        # Run PCA
        pca = PCA(n_components=n_components)
        pca_result = pca.fit_transform(pivot_zscore.values)

        explained_variance = pca.explained_variance_ratio_

        # Interpretation based on chip count
        interpretation = self._interpret_pca_results(
            explained_variance,
            n_chips,
            n_samples
        )

        logger.info(f"  PCA complete:")
        logger.info(f"    PC1 variance: {explained_variance[0]:.1%}")
        logger.info(f"    Interpretation: {interpretation['summary']}")

        if interpretation['warning']:
            logger.warning(f"  ⚠ {interpretation['warning']}")

        # Store results
        components_dict = {}
        for i, sample in enumerate(samples):
            components_dict[sample] = {
                f'PC{j+1}': float(pca_result[i, j])
                for j in range(n_components)
            }

        self.results['batch_effects']['pca'] = {
            'n_samples': n_samples,
            'n_chips': n_chips,
            'probes_processed': int(pivot.shape[1]),
            'samples_analyzed': int(n_samples),
            'components': n_components,
            'explained_variance': [float(v) for v in explained_variance],
            'components': components_dict,
            'interpretation': interpretation
        }

        logger.info(f"  [OK] PCA analysis complete")

    except Exception as e:
        import traceback
        logger.error(f"  PCA analysis failed: {e}")
        logger.error(traceback.format_exc())
        self.results['batch_effects']['pca'] = {
            'error': str(e),
            'traceback': traceback.format_exc()
        }


def _interpret_pca_results(self, explained_variance, n_chips, n_samples):
    """
    Interpretiert PCA-Ergebnisse basierend auf Chip-Anzahl

    Returns:
        {
            'summary': str,
            'warning': str or None,
            'recommendations': list
        }
    """
    pc1_variance = explained_variance[0]

    if n_chips == 1:
        # Single chip interpretation
        if pc1_variance > 0.3:
            return {
                'summary': 'High within-chip variability detected',
                'warning': 'PC1 explains >30% variance - possible quality issues',
                'recommendations': [
                    'Check for systematic technical artifacts',
                    'Verify sample quality metrics',
                    'Consider re-running problematic samples'
                ]
            }
        else:
            return {
                'summary': 'Normal within-chip variability',
                'warning': None,
                'recommendations': []
            }

    else:
        # Multi-chip interpretation
        if pc1_variance > 0.4:
            return {
                'summary': f'Strong batch effect detected between {n_chips} chips',
                'warning': f'PC1 explains {pc1_variance:.1%} variance - significant chip-to-chip differences',
                'recommendations': [
                    'Apply batch correction (e.g., ComBat)',
                    'Check chip processing dates/conditions',
                    'Consider chip as covariate in downstream analysis',
                    'Visualize PCA plot to identify problematic chips'
                ]
            }
        elif pc1_variance > 0.25:
            return {
                'summary': f'Moderate batch effect between {n_chips} chips',
                'warning': f'PC1 explains {pc1_variance:.1%} variance - some chip-to-chip variation',
                'recommendations': [
                    'Monitor chip effects in downstream analysis',
                    'Consider batch correction if needed'
                ]
            }
        else:
            return {
                'summary': f'Low batch effect between {n_chips} chips',
                'warning': None,
                'recommendations': ['Chips appear consistent']
            }
```

---

## Visualisierung: Chip-Count-Agnostic

Die Chip-Visualisierung funktioniert automatisch mit 1-4 Chips:

```javascript
// Frontend detektiert automatisch vorhandene Chips
function updateChipDisplay(data) {
    const container = document.getElementById('chip-grid-container');
    container.innerHTML = '';

    const nChips = Object.keys(data.chips).length;

    // Grid passt sich an: 1 Chip → 1 Column, 2-4 Chips → 2x2 Grid
    if (nChips === 1) {
        container.style.gridTemplateColumns = '1fr';
    } else if (nChips === 2) {
        container.style.gridTemplateColumns = 'repeat(2, 1fr)';
    } else {
        container.style.gridTemplateColumns = 'repeat(2, 1fr)';
    }

    // Render chips
    Object.entries(data.chips).forEach(([chipId, chipData]) => {
        const chipDiv = createChipElement(chipId, chipData);
        container.appendChild(chipDiv);
    });
}
```

---

## Zusammenfassung

### ✅ Funktioniert mit 1-4 Chips:

| Chips | Samples | PCA Components | Interpretation |
|-------|---------|----------------|----------------|
| 1     | 24      | 5              | Within-chip variability |
| 2     | 48      | 10             | Batch-effect detection |
| 3     | 72      | 10             | Batch-effect detection |
| 4     | 96      | 10             | Batch-effect detection |

### 🎯 Kritische Regel:

**Immer ALLE verfügbaren Samples zusammen analysieren!**
- ✅ PCA(24 samples) wenn 1 Chip
- ✅ PCA(48 samples) wenn 2 Chips
- ✅ PCA(72 samples) wenn 3 Chips
- ✅ PCA(96 samples) wenn 4 Chips

**NIEMALS:**
- ❌ PCA pro Chip einzeln → verliert Inter-Chip-Information

### 📊 Performance-Strategie:

**1 Chip:**
- Sequential processing
- PCA in Haupt-Pipeline (Step 6)
- Zeit: ~5 Minuten

**2-4 Chips:**
- Parallel processing (Steps 1-3)
- Merged PCA in separatem Container
- Zeit: ~7 Minuten (vs. 20 Minuten sequenziell)

---

**Status:** Design komplett, wartet auf Analyse-Ende für Implementierung
