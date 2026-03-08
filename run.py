
import sys
import argparse
import subprocess
from pathlib import Path
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Add src to python path so scripts can import trading_bot package
src_path = Path("src").resolve()
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))
    # Also set PYTHONPATH env var for subprocesses
    os.environ["PYTHONPATH"] = str(src_path) + os.pathsep + os.environ.get("PYTHONPATH", "")

def run_script(script_name, args=[]):
    """Run a script from the scripts directory"""
    script_path = Path("scripts") / script_name
    if not script_path.exists():
        print(f"Error: Script {script_name} not found in scripts directory.")
        return False
    
    cmd = [sys.executable, str(script_path)] + args
    print(f"Running: {' '.join(cmd)}")
    try:
        subprocess.run(cmd, check=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error running {script_name}: {e}")
        return False

def check_env():
    """Check environment configuration"""
    print("Checking environment configuration...")
    data_dir = os.getenv("DATA_DIR")
    reports_dir = os.getenv("REPORTS_DIR")
    
    print(f"DATA_DIR: {data_dir}")
    print(f"REPORTS_DIR: {reports_dir}")
    
    if not data_dir or not reports_dir:
        print("Warning: DATA_DIR or REPORTS_DIR not set in .env")
    else:
        Path(data_dir).mkdir(parents=True, exist_ok=True)
        Path(reports_dir).mkdir(parents=True, exist_ok=True)
        print("Environment directories verified.")

def main():
    parser = argparse.ArgumentParser(description="Autonomous Forex Trading Bot CLI")
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Command: retrieve
    retrieve_parser = subparsers.add_parser("retrieve", help="Retrieve data from MT5")
    retrieve_parser.add_argument("--days", type=int, default=365, help="Days to fetch")
    retrieve_parser.add_argument("symbols", nargs="*", help="Symbols to fetch")

    # Command: analyze-phase1
    subparsers.add_parser("analyze-phase1", help="Run Phase 1: Deep Statistical Analysis")

    # Command: analyze-phase2
    subparsers.add_parser("analyze-phase2", help="Run Phase 2: Multi-Timeframe Dependency Analysis")

    # Command: backtest
    subparsers.add_parser("backtest", help="Run Phase 3: Comprehensive Backtesting")

    # Command: report
    subparsers.add_parser("report", help="Generate Comparison Report")
    
    # Command: train-model
    train_parser = subparsers.add_parser("train-model", help="Train LSTM Predictor")
    train_parser.add_argument("pair", nargs="?", default="EURUSD", help="Pair to train on")
    train_parser.add_argument("tf", nargs="?", default="15min", help="Timeframe to use")

    # Command: train-rl
    rl_parser = subparsers.add_parser("train-rl", help="Train RL Agent (PPO)")
    rl_parser.add_argument("pair", nargs="?", default="EURUSD", help="Pair to train on")
    rl_parser.add_argument("tf", nargs="?", default="15min", help="Timeframe to use")
    
    # Command: backtest-portfolio
    subparsers.add_parser("backtest-portfolio", help="Run Ensemble Portfolio Simulation")

    # Command: optimize
    opt_parser = subparsers.add_parser("optimize", help="Optimize Strategy Parameters")
    opt_parser.add_argument("pair", nargs="?", default="EURUSD", help="Pair to optimize")

    # Command: check-env
    subparsers.add_parser("check-env", help="Check environment configuration")

    # Command: final
    subparsers.add_parser("final", help="Run Final Comprehensive Strategy Search")

    # Command: all
    subparsers.add_parser("all", help="Run all analysis and backtesting (Phase 1 -> Phase 2 -> Phase 3 -> Report)")

    args = parser.parse_args()

    if args.command == "retrieve":
        script_args = []
        if args.symbols:
            script_args.extend(args.symbols)
        # Note: data_retrive.py doesn't seem to take days as arg based on my read, but uses hardcoded default or sys.argv[1:] for symbols.
        # If we want to support days we might need to modify data_retrive.py further, but for now let's pass symbols.
        run_script("data_retrive.py", script_args)

    elif args.command == "analyze-phase1":
        run_script("phase1_deep_statistical_analysis.py")

    elif args.command == "analyze-phase2":
        run_script("phase2_multitf_dependency_analysis.py")

    elif args.command == "backtest":
        run_script("phase3_comprehensive_backtesting.py")

    elif args.command == "report":
        run_script("generate_comparison_report.py")

    elif args.command == "train-model":
        run_script("train_model.py", [args.pair, args.tf])

    elif args.command == "train-rl":
        run_script("train_rl_agent.py", [args.pair, args.tf])
        
    elif args.command == "backtest-portfolio":
        run_script("backtest_portfolio.py")

    elif args.command == "optimize":
        run_script("optimize_strategy.py", [args.pair])

    elif args.command == "check-env":
        check_env()

    elif args.command == "final":
        run_script("final_strategy_search.py")

    elif args.command == "all":
        if run_script("phase1_deep_statistical_analysis.py"):
            if run_script("phase2_multitf_dependency_analysis.py"):
                if run_script("phase3_comprehensive_backtesting.py"):
                    run_script("generate_comparison_report.py")
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
