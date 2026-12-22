"""Build a local coding-context preview. Does not call or install any model."""
import argparse
from pathlib import Path
from types import SimpleNamespace
from stan_coding_context import build_request
from stan_user_preferences import set_network

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("--project",type=Path,help="Explicit local source folder to inspect")
    parser.add_argument("--previous",action="append",default=[],help="Relevant earlier user message; repeat as needed")
    parser.add_argument("--network",action="store_true",help="Fetch fixed official documentation URLs; off by default")
    args=parser.parse_args()
    set_network(args.network)
    project=SimpleNamespace(root=args.project)
    history=[{"role":"user","content":line} for line in args.previous]
    print(build_request(project,args.task,history,auto_reference=args.network,project_search=args.project is not None))
if __name__=="__main__":
    main()
