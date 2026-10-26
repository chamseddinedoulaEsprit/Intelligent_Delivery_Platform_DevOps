"""Write the reviewable diff only; never edit application files."""
import difflib
from pathlib import Path


def prepare(root):
    root = Path(root)
    replacements = {
        'model_workflow/server.py': [
            ('class Runtime(BaseRuntime):', 'from analysis_services.server_extension import AnalysisRuntimeMixin, AnalysisHandlerMixin, execute_analysis\n\nclass Runtime(AnalysisRuntimeMixin, BaseRuntime):'),
            ('                cancel=lambda:self.store.job(key)[\'cancel_requested\']\n',
             '                cancel=lambda:self.store.job(key)[\'cancel_requested\']\n'
             '                if payload.get(\'_analysis\'):\n'
             '                    execute_analysis(self,key,payload,cancel)\n'
             '                    continue\n'),
            ('class Handler(BaseHandler):', 'class Handler(AnalysisHandlerMixin, BaseHandler):')],
        'model_workflow/dashboard.html': [
            ('</script></html>', '</script>\n<script type="module">\nimport {mountAnalyses} from "/analysis/assets/dashboard.js";\nmountAnalyses(document.body, api);\n</script></html>')]
    }
    diff = []
    for name, edits in replacements.items():
        before = (root/name).read_text(encoding='utf-8')
        after = before
        for old,new in edits:
            if after.count(old) != 1:
                raise ValueError('Expected unique integration anchor in ' + name)
            after = after.replace(old,new)
        diff.extend(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='a/'+name,tofile='b/'+name))
    output = root/'artifacts/explainers-integration-proposed.diff'
    with output.open('x',encoding='utf-8',newline='\n') as handle:
        handle.write(''.join(diff))
    return output


if __name__ == '__main__':
    print(prepare(Path(__file__).resolve().parents[1]))
