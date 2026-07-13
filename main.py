import argparse, time
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from core.project_manager import ProjectManager
from core.file_writer import append_log
from core.ai_provider import AIProvider
from core.roblox_exporter import create_roblox_tree
from core.progress import progress, reset_progress
from agents.game_director import GameDirectorAgent
from agents.terrain_builder import TerrainBuilderAgent
from agents.scripter import ScripterAgent
from agents.ui_designer import UIDesignerAgent
from agents.balancer import BalancerAgent
from agents.bug_hunter import BugHunterAgent
from agents.updater import UpdateAgent
from agents.asset_planner import AssetPlannerAgent
from agents.improver import ImproverAgent
from agents.dev_team import FullDevTeamAgent
console=Console(); pm=ProjectManager()
def show_outputs(paths):
    table=Table(title='Generated Files'); table.add_column('File')
    for path in paths: table.add_row(str(path))
    console.print(table)
def cmd_new(args):
    p=pm.create_project(args.name); create_roblox_tree(p); console.print(f'[bold green]Created project:[/bold green] {p}')
def cmd_build(args):
    reset_progress()
    p=pm.ensure_project(args.name); idea=' '.join(args.idea); outputs=[]
    progress(f"Build started for project={p.name} idea_chars={len(idea)}")
    progress("Creating Roblox Studio folder tree")
    outputs.extend(create_roblox_tree(p))
    progress("Director Agent: writing game design blueprint")
    outputs.append(GameDirectorAgent().run(p,idea))
    progress("Terrain Agent: writing world/terrain plan")
    outputs.append(TerrainBuilderAgent().run(p,idea))
    progress("UI Agent: writing interface plan")
    outputs.append(UIDesignerAgent().run(p,idea))
    progress("Asset Agent: writing asset production list")
    outputs.append(AssetPlannerAgent().run(p,idea))
    progress("Balance Agent: reviewing economy and pacing")
    outputs.append(BalancerAgent().run(p,idea))
    progress("Scripter Agent: writing starter Lua scripts")
    outputs.extend(ScripterAgent().starter_pack(p))
    progress("Bug Hunter Agent: scanning scripts and AI reviewing")
    outputs.append(BugHunterAgent().run(p))
    progress("Update Agent: writing first update plan")
    outputs.append(UpdateAgent().run(p,idea))
    append_log(p/'logs'/'factory.log', f'Full AI build: {idea}')
    progress(f"Build complete. files_created_or_updated={len(outputs)}")
    show_outputs(outputs)

def cmd_script(args):
    reset_progress()
    p=pm.ensure_project(args.name); req=' '.join(args.request); out=[]
    progress(f"Script generation started for project={p.name}")
    progress(f"Scripter Agent: generating request_chars={len(req)}")
    out.append(ScripterAgent().run(p,req))
    progress("Bug Hunter Agent: reviewing generated scripts")
    out.append(BugHunterAgent().run(p))
    append_log(p/'logs'/'factory.log', f'AI script: {req}')
    progress(f"Script command complete. files_created_or_updated={len(out)}")
    show_outputs(out)

def cmd_bugs(args):
    reset_progress()
    p=pm.ensure_project(args.name)
    progress(f"Bug Hunter Agent: scanning project={p.name}")
    out=BugHunterAgent().run(p)
    progress("Bug scan complete")
    show_outputs([out])

def cmd_update(args):
    reset_progress()
    p=pm.ensure_project(args.name); focus=' '.join(args.focus) if args.focus else ''
    progress(f"Update Agent: generating update plan for project={p.name}")
    out=UpdateAgent().run(p, focus)
    progress("Update plan complete")
    show_outputs([out])

def cmd_factory(args):
    reset_progress()
    p=pm.ensure_project(args.name); outputs=[]; focus=' '.join(args.focus) if args.focus else 'improve weakest area'
    progress(f"Factory started project={p.name} cycles={args.cycles} focus={focus}")
    progress("Tip: dots from Ollama mean live generation is still running, not frozen")
    for i in range(1,args.cycles+1):
        console.print(Panel(f'Factory cycle {i}/{args.cycles}: {focus}', title='RobloxForgeAI'))
        progress(f"Cycle {i}: reading project context and choosing one missing system")
        progress(f"Cycle {i}: Improver Agent generating complete Luau script")
        outputs.append(ImproverAgent().run(p, f'{focus} cycle {i}'))
        progress(f"Cycle {i}: Update Agent generating patch/update plan")
        outputs.append(UpdateAgent().run(p, f'{focus} cycle {i}'))
        progress(f"Cycle {i}: Balance Agent checking economy, rewards, and pacing")
        outputs.append(BalancerAgent().run(p, f'{focus} cycle {i}'))
        progress(f"Cycle {i}: Bug Hunter Agent scanning and reviewing code")
        outputs.append(BugHunterAgent().run(p))
        append_log(p/'logs'/'factory.log', f'AI factory cycle {i}: {focus}')
        progress(f"Cycle {i}: complete. total_files_created_or_updated={len(outputs)}")
        if args.sleep>0 and i<args.cycles:
            progress(f"Sleeping {args.sleep}s before next cycle")
            time.sleep(args.sleep)
    progress("Factory finished")
    show_outputs(outputs)


def cmd_team_build(args):
    reset_progress()
    p = pm.ensure_project(args.name)
    idea = ' '.join(args.idea)
    mode = getattr(args, 'mode', 'fast')
    skip_review = bool(getattr(args, 'skip_review', False))
    progress(f"Full AI Dev Team started project={p.name} mode={mode} idea_chars={len(idea)}")
    outputs = FullDevTeamAgent().team_build(p, idea, mode=mode, skip_review=skip_review)
    progress(f"Full AI Dev Team complete. files_created_or_updated={len(outputs)}")
    show_outputs(outputs)

def cmd_polish(args):
    reset_progress()
    p = pm.ensure_project(args.name)
    focus = ' '.join(args.focus) if args.focus else 'make the first 10 minutes playable and polished'
    progress(f"Polish team started project={p.name} focus={focus}")
    outputs = FullDevTeamAgent().polish(p, focus=focus)
    progress(f"Polish team complete. files_created_or_updated={len(outputs)}")
    show_outputs(outputs)

def cmd_qa(args):
    reset_progress()
    p = pm.ensure_project(args.name)
    progress(f"QA/Security/Performance team started project={p.name}")
    outputs = FullDevTeamAgent().qa_only(p)
    progress(f"QA team complete. files_created_or_updated={len(outputs)}")
    show_outputs(outputs)

def cmd_status(args):
    p=pm.ensure_project(args.name); table=Table(title=f'Project Status: {args.name}'); table.add_column('Area'); table.add_column('Files')
    for folder in ['docs','scripts','ui','terrain','reports','updates','assets','RobloxStudio','logs']:
        table.add_row(folder, str(len([x for x in (p/folder).glob('**/*') if x.is_file()]) if (p/folder).exists() else 0))
    console.print(table)
def cmd_projects(args):
    table=Table(title='RobloxForgeAI Projects'); table.add_column('Project'); table.add_column('Path')
    for p in pm.list_projects(): table.add_row(p.name, str(p))
    console.print(table)
def cmd_ollama_check(args):
    try:
        models, default=AIProvider().status(); console.print(Panel(f'Ollama is working\nModels: {", ".join(models)}\nDefault: {default}', title='Ollama Check', style='green'))
    except Exception as exc: console.print(Panel(f'Ollama failed: {exc}', title='Ollama Check', style='red'))
def main():
    parser=argparse.ArgumentParser(description='RobloxForgeAI local Ollama agent-team project builder'); sub=parser.add_subparsers(dest='command')
    p=sub.add_parser('new', help='Create project'); p.add_argument('name'); p.set_defaults(func=cmd_new)
    p=sub.add_parser('build', help='Generate full AI project'); p.add_argument('name'); p.add_argument('idea', nargs='+'); p.set_defaults(func=cmd_build)
    p=sub.add_parser('script', help='Generate AI Roblox Lua system'); p.add_argument('name'); p.add_argument('request', nargs='+'); p.set_defaults(func=cmd_script)
    p=sub.add_parser('bugs', help='AI review scripts'); p.add_argument('name'); p.set_defaults(func=cmd_bugs)
    p=sub.add_parser('update', help='Generate update plan'); p.add_argument('name'); p.add_argument('focus', nargs='*'); p.set_defaults(func=cmd_update)
    p=sub.add_parser('factory', help='Run AI improvement cycles'); p.add_argument('name'); p.add_argument('--cycles', type=int, default=3); p.add_argument('--sleep', type=int, default=0); p.add_argument('--focus', nargs='*', default=[]); p.set_defaults(func=cmd_factory)

    p=sub.add_parser('team-build', help='Run full AI Roblox dev team build'); p.add_argument('name'); p.add_argument('idea', nargs='+'); p.add_argument('--mode', choices=['fast','full'], default='fast'); p.add_argument('--skip-review', action='store_true'); p.set_defaults(func=cmd_team_build)
    p=sub.add_parser('polish', help='Run polish team and add one improvement script'); p.add_argument('name'); p.add_argument('--focus', nargs='*', default=[]); p.set_defaults(func=cmd_polish)
    p=sub.add_parser('qa', help='Generate QA/security/performance release checks'); p.add_argument('name'); p.set_defaults(func=cmd_qa)
    p=sub.add_parser('status', help='Show status'); p.add_argument('name'); p.set_defaults(func=cmd_status)
    p=sub.add_parser('projects', help='List projects'); p.set_defaults(func=cmd_projects)
    p=sub.add_parser('ollama-check', help='Check Ollama'); p.set_defaults(func=cmd_ollama_check)
    args=parser.parse_args()
    if not getattr(args,'command',None): console.print(Panel('RobloxForgeAI v2\nUse a command below. Goblin upgraded.', style='cyan')); parser.print_help(); return
    args.func(args)
if __name__=='__main__': main()
