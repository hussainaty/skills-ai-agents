# AI, machine learning and agentic work

Area 7 of 10 under [ai-agent-skills](https://github.com/hussainaty/ai-agent-skills), which installs every area together.

## Skills

- `chatbot-to-agent`
- `session-supervisor`
- `workflow-all`
- `agent-workflow-pipeline`
- `remote-agent-graphify`
- `skill-eval`: with/without test bench for any skill (see its SKILL.md for the calibration numbers)

Third-party skills in `vendor/` keep their own licences: see [VENDOR.md](VENDOR.md).

## Check

```
python tools/validate_skills.py skills vendor
python tools/skill_pack.py verify
```
