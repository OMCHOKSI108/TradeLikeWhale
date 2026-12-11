import pandas as pd
import numpy as np
from itertools import combinations
from strategies.EnsembleBestStrategy.python.optimization.objective import _objective

def run_optimization(df_base, n_trials=50, callback=None):
    """
    Run Optuna optimization on prepared market data.

    Returns
    -------
    best_params   : dict
    trial_history : list of dicts (one per trial)
    study         : the Optuna study object
    """
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    trial_history = []

    def _cb(study, trial):
        rec = {'trial': trial.number, 'score': round(trial.value, 2) if trial.value is not None else -1000, 'profit': round(trial.user_attrs.get('profit', 0), 2), 'win_rate': round(trial.user_attrs.get('win_rate', 0), 1), 'trades': trial.user_attrs.get('trades', 0), 'max_drawdown': round(trial.user_attrs.get('max_drawdown', 0), 1)}
        for k in ['ema_fast', 'ema_slow', 'w_trend', 'w_rsi', 'w_stoch', 'w_macd', 'w_bb', 'w_momentum', 'w_volume', 'sl_atr', 'tp_atr', 'adx_threshold', 'signal_threshold']:
            rec[k] = round(trial.params.get(k, 0), 3)
        trial_history.append(rec)
        if callback:
            callback(trial.number + 1, n_trials, study.best_value, study.best_params)
    study = optuna.create_study(direction='maximize')
    study.optimize(lambda t: _objective(t, df_base), n_trials=n_trials, callbacks=[_cb])
    best_params = dict(study.best_params)
    best_params.setdefault('use_multitf_filter', False)
    return (best_params, trial_history, study)
