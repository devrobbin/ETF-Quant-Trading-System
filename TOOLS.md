# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — the stuff that's unique to your setup.

## What Goes Here

Things like:

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- Anything environment-specific

## Current Configuration

### AI Tools
- **OpenClaw**: Running locally
  - Version: 2026.2.2-3 (checking for updates)
  - Location: `/usr/lib/node_modules/openclaw`
  - Config: `~/.openclaw/config.json`
  
- **OpenCode**: Installed at `/usr/local/bin/opencode`
  - Version: 1.1.51
  - Binary: `/root/.opencode/bin/opencode`
  - Supported models: 7 (including free tiers)

### Update Monitoring
- **Script**: `/root/.openclaw/workspace/tools/check-openclaw-updates.sh`
- **Frequency**: Daily (via heartbeat)
- **Latest detected**: v2026.2.3 (released 2026-02-05)

### Git Repository
- **Location**: `/root/.openclaw/workspace`
- **Status**: Uncommitted changes present
- **Branch**: (default)

### Node.js Environment
- **Version**: v22.22.0
- **npm**: 10.9.4
- **Global packages**: openclaw, opencode-ai, gh, bun

### System Info
- **OS**: Ubuntu 24.04 LTS (Noble Numbat)
- **Kernel**: 6.8.0-55-generic
- **Architecture**: x86_64

## SSH Hosts (To be configured)

```markdown
### home-server
- Host: 192.168.1.100 (example)
- User: admin
- Key: ~/.ssh/home-server

### work-vps
- Host: 203.0.113.10 (example)
- User: ubuntu
- Key: ~/.ssh/work-vps
```

## TTS Preferences (To be configured)

```markdown
### Voice Settings
- Preferred voice: "Nova" (warm, slightly British) - example
- Default speaker: Kitchen HomePod - example
- Fallback: System default

### Usage
- Stories: Use voice for summaries
- Alerts: Use voice for important notifications
- Code reviews: Read aloud when requested
```

## Cameras (To be configured)

```markdown
### living-room
- Location: Main area
- Angle: 180° wide angle
- Trigger: Motion-activated
- Recording: 24/7

### front-door
- Location: Entrance
- Trigger: Motion + Doorbell
- Recording: Event-based
```

## Device Nicknames (To be configured)

```markdown
| Device | Nickname | Location |
|--------|----------|----------|
| iPhone 15 Pro | "Phone" | Mobile |
| MacBook Pro | "Laptop" | Office |
| HomePod Mini | "Kitchen" | Kitchen |
| Apple TV 4K | "Living Room" | Living Room |
```

## Environment Variables (Important)

```bash
# API Keys (NEVER commit these to Git!)
export OPENAI_API_KEY='sk-...'
export ANTHROPIC_API_KEY='sk-ant-...'
export ZHIPU_API_KEY='...'

# Service URLs
export OPENCODE_API_URL='https://opencode.ai'

# Custom paths
export CUSTOM_TOOLS_PATH='/root/.openclaw/workspace/tools'
```

## Common Aliases (To be added to .bashrc)

```bash
# Navigation
alias ws='cd /root/.openclaw/workspace'
alias skills='cd /root/.openclaw/workspace/skills'

# OpenClaw
alias oc='openclaw'
alias oc-logs='tail -f /root/.openclaw/logs/*.log'

# Updates
alias check-updates='/root/.openclaw/workspace/tools/check-openclaw-updates.sh'

# Git shortcuts
alias gs='git status'
alias ga='git add'
alias gc='git commit -m'
alias gp='git push'
```

## Quick Commands Reference

```bash
# Check OpenClaw version
openclaw --version

# Update OpenClaw (may need sudo)
sudo npm install -g openclaw@latest

# Check OpenCode version
opencode --version

# Update OpenCode
curl -fsSL https://opencode.ai/install | bash

# View workspace status
cd /root/.openclaw/workspace && git status

# Run update check
bash /root/.openclaw/workspace/tools/check-openclaw-updates.sh
```

## To-Do / Future Improvements

- [ ] Configure SSH hosts for remote servers
- [ ] Set up TTS voice preferences
- [ ] Add camera configurations if applicable
- [ ] Create device nickname mappings
- [ ] Set up environment variables for API keys (securely)
- [ ] Add custom aliases to `.bashrc`
- [ ] Configure preferred models for OpenClaw
- [ ] Set up automated backup for workspace
- [ ] Add more skills as needed
- [ ] Document common workflows

---

*This is a living document. Update it as your setup evolves.*
