// ChatGPT
(async () => {
    const templates = [...new Set(
        Object.values(warnings).flatMap(category =>
            category.warnings.flatMap(warning =>
                warning.templates.map(t => t.template)
            )
        )
    )];

    const api = new mw.Api();
    const results = [];

    for (let i = 0; i < templates.length; i += 50) {
        const batch = templates.slice(i, i + 50);

        const data = await api.get({
            action: "query",
            format: "json",
            formatversion: 2,
            titles: batch.map(t => "Template:" + t).join("|"),
            redirects: 1,
            converttitles: 1
        });

        const query = data.query;
        const aliases = {};

        function key(title) {
            return title.replace(/_/g, " ").toLowerCase();
        }

        // 处理标题规范化
        for (const r of query.normalized || []) {
            aliases[key(r.from)] = r.to;
        }

        // 处理跨语言转换（如果有）
        for (const r of query.converted || []) {
            aliases[key(r.from)] = r.to;
        }

        // 处理重定向
        for (const r of query.redirects || []) {
            aliases[key(r.from)] = r.to;
        }

        // 建立页面索引
        const pageMap = new Map(
            query.pages.map(p => [key(p.title), p])
        );

        for (const name of batch) {
            const original = "Template:" + name;
            let target = original;
            const visited = new Set();

            // 逐级解析标题转换和重定向
            while (aliases[key(target)] &&
                   !visited.has(key(target))) {
                visited.add(key(target));
                target = aliases[key(target)];
            }

            const page = pageMap.get(key(target));
            const exists = !!page && !("missing" in page);

            const redirected = exists &&
                key(target) !== key(original);

            results.push({
                模板: name,
                状态: !exists ? "不存在" :
                    redirected ? "重定向/规范化" : "存在",
                实际页面: exists ? page.title : "-",
                链接: exists
                    ? "https://zh.wikipedia.org/wiki/" +
                      encodeURIComponent(page.title.replace(/ /g, "_"))
                    : ""
            });
        }
    }

    console.table(results);

    console.log("检查统计：", {
        总数: results.length,
        存在: results.filter(x => x.状态 === "存在").length,
        重定向: results.filter(x =>
            x.状态 === "重定向/规范化"
        ).length,
        不存在: results.filter(x => x.状态 === "不存在").length
    });

    // 导出 CSV
    const csv = [
        ["模板", "状态", "实际页面", "链接"],
        ...results.map(x => [
            x.模板, x.状态, x.实际页面, x.链接
        ])
    ].map(row =>
        row.map(v =>
            '"' + String(v).replace(/"/g, '""') + '"'
        ).join(",")
    ).join("\r\n");

    const blob = new Blob(["\uFEFF" + csv], {
        type: "text/csv;charset=utf-8"
    });

    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "zhwiki-warning-templates.csv";
    a.click();

    setTimeout(() => URL.revokeObjectURL(url), 1000);

})();
