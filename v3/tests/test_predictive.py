from v3.model.predictive import generate_dataset,baseline,benchmark,compare_anomalies

def test_reproducible_dataset(): assert generate_dataset(10)==generate_dataset(10)
def test_dataset_size(): assert len(generate_dataset(50))==50
def test_baseline_positive(): assert baseline(generate_dataset(50))>0
def test_four_models():
    import pytest; pytest.importorskip('sklearn')
    rows=benchmark(generate_dataset(50)); assert len(rows)==5  # baseline + 4 modeles reels
def test_rule_ml_comparison(): assert set(compare_anomalies(generate_dataset(50)))=={'rules','ml','divergences','isolation_forest'}


def test_split_no_overlap_and_sizes():
    from v3.model.predictive import split_dataset
    rows = generate_dataset(100, seed=7)
    train, test = split_dataset(rows, test_ratio=0.2, seed=42)
    assert len(train) == 80 and len(test) == 20
    assert {id(r) for r in train}.isdisjoint({id(r) for r in test})
    train2, _ = split_dataset(rows, test_ratio=0.2, seed=42)
    assert [id(r) for r in train2] == [id(r) for r in train]  # reproductible


def test_features_exclude_target():
    from v3.model.predictive import FEATURE_COLUMNS, build_features
    df = build_features(generate_dataset(20))
    assert list(df.columns) == FEATURE_COLUMNS == ["line", "vehicle", "hour", "weekday", "duration", "is_peak"]
    assert "delay" not in df.columns


def test_train_benchmark_is_real_and_beats_baseline():
    import pytest; pytest.importorskip("sklearn")
    from v3.model.predictive import train_benchmark
    out = train_benchmark(generate_dataset(600, seed=42), seed=42)
    models = [r for r in out["results"] if r["role"] != "Référence"]
    assert len(models) == 4
    assert sum(1 for r in models if r["role"] == "Champion") == 1
    champion = next(r for r in models if r["role"] == "Champion")
    assert champion["mae"] == min(r["mae"] for r in models)
    assert champion["mae"] < out["baseline_mae"]
    assert out["train_size"] == 480 and out["test_size"] == 120


def test_predict_delay_returns_finite_value():
    import pytest; pytest.importorskip("sklearn")
    from v3.model.predictive import predict_delay, train_benchmark
    out = train_benchmark(generate_dataset(600, seed=3), seed=3)
    value = predict_delay(out["champion_model"], "L05", "VH-209", 8, 2, 36.0)
    assert isinstance(value, float) and -20 < value < 60


def test_compare_divergences_is_symmetric_difference():
    import pytest; pytest.importorskip("sklearn")
    from v3.model.predictive import SyntheticTrip, compare_anomalies
    rows = [SyntheticTrip("L01", "VH-201", 8, 1, 30.0, d) for d in (35.0, 28.0, 0.0, -20.0, 5.0)]
    out = compare_anomalies(rows)
    # regles: delay>30 -> {0} ; seuil |x-moy(13.6)|>18 -> {0,1,3} ; symdiff = {1,3} = 2
    assert out["rules"] == 1 and out["ml"] == 3 and out["divergences"] == 2
    assert out["isolation_forest"] >= 0
