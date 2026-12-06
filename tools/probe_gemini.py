"""Single fictional live probe. Run from root: python -m tools.probe_gemini."""
import json
from core.config import configured_model, settings
from core.models import ModelError
from core.runtime import load_hr_policies


def main():
    model = configured_model(settings())
    if model is None:
        raise SystemExit('Configure the key and confirm the Free tier before a live probe.')
    try:
        result = model.answer('What is the annual leave allowance?', load_hr_policies())
        print(json.dumps({'model': model.model, 'response': result}, ensure_ascii=False))
    except ModelError as exc:
        print(json.dumps({'model': model.model, 'error_code': exc.code, 'http_status': exc.http_status}))
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
