#!/bin/bash
# OpenClaw 更新检查脚本
# 用法: ./check-openclaw-updates.sh

REPO="openclaw/openclaw"
CACHE_FILE="/root/.openclaw/workspace/.openclaw-last-release"
FEISHU_USER="ou_dc65876304404434699d5d6a907b4f4d"

echo "🔍 正在检查 OpenClaw 更新..."
echo "仓库: $REPO"
echo ""

# 获取最新 release
LATEST_RELEASE=$(gh release view --repo "$REPO" --json tagName,name,publishedAt,body 2>/dev/null)

if [ $? -ne 0 ]; then
    echo "❌ 获取 release 信息失败"
    exit 1
fi

# 解析 release 信息
TAG=$(echo "$LATEST_RELEASE" | jq -r '.tagName')
NAME=$(echo "$LATEST_RELEASE" | jq -r '.name')
PUBLISHED=$(echo "$LATEST_RELEASE" | jq -r '.publishedAt')
BODY=$(echo "$LATEST_RELEASE" | jq -r '.body' | head -50)

echo "✅ 最新版本: $TAG"
echo "📛 名称: $NAME"
echo "📅 发布时间: $PUBLISHED"
echo ""

# 检查是否有新版本
if [ -f "$CACHE_FILE" ]; then
    LAST_TAG=$(cat "$CACHE_FILE")
    if [ "$TAG" = "$LAST_TAG" ]; then
        echo "✅ 已经是最新版本 ($TAG)，无需更新"
        exit 0
    else
        echo "🎉 发现新版本！"
        echo "   旧版本: $LAST_TAG"
        echo "   新版本: $TAG"
        echo ""
        IS_NEW=true
    fi
else
    echo "📝 首次检查，记录当前版本: $TAG"
    IS_NEW=true
fi

# 保存当前版本
echo "$TAG" > "$CACHE_FILE"

# 如果有新版本，生成报告
if [ "$IS_NEW" = true ]; then
    REPORT="🚀 OpenClaw 新版本发布通知

📦 版本: $TAG
📛 名称: $NAME
📅 发布时间: $PUBLISHED
📋 更新内容摘要:

${BODY}

---
💡 如需查看完整更新日志:
https://github.com/$REPO/releases/tag/$TAG

🤖 此消息由 OpenClaw 更新监控脚本自动生成
"

    echo "📤 生成报告:"
    echo "$REPORT"
    
    # 这里可以添加发送通知的逻辑
    # 例如通过 OpenClaw 的 message 工具
fi

echo ""
echo "✅ 检查完成"