# Where this skill came from

`SKILL.md` in this folder is a verbatim copy of `nano-skill/nano-coding/SKILL.md`
from [NVlabs/nanolize](https://github.com/NVlabs/nanolize) (Apache-2.0), upstream
commit `19b7dc0bcf1693bdd56b28cf46c75ce7e06537f2`, sha256 `4cc67a85195972b0…`,
4,552 bytes. Do not edit it here: a local edit breaks the copy and the next pull
silently reverts it. Take upstream's version, or carry the disagreement in
`code-doctrine` (our house standard) instead.

Re-pull:

```bash
git clone --depth 1 https://github.com/NVlabs/nanolize.git /tmp/nanolize-skills && \
  cp /tmp/nanolize-skills/nano-skill/nano-coding/SKILL.md \
     ~/.hermes/skills-canonical/software-development/nano-coding/SKILL.md
```

## Precedence

`code-doctrine` is the house standard and wins where the two disagree. The one
place they do is comments: nano-coding allows one-line why/units/SAFETY notes,
while the fleet rule is no comments in a repo unless absolutely necessary. The
stricter rule is the one that applies, and it is the one carried always-on.

`nano-code2video` (the sibling skill, procedural video and shaders) is
deliberately not installed: nothing in this fleet writes GLSL, Blender or
Three.js.
