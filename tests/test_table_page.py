"""可选的界面回归测试。安装 Playwright 和 Chromium 后设置 BOM_BROWSER_TESTS=1。"""
import os
import unittest
from pathlib import Path


@unittest.skipUnless(os.getenv('BOM_BROWSER_TESTS') == '1', '需要 Playwright 和 Chromium')
class TablePageTest(unittest.TestCase):
    def test_validation_uses_submitted_rows_and_ignores_stale_results(self):
        from playwright.sync_api import sync_playwright

        template = Path(__file__).resolve().parents[1] / 'templates' / 'upload.html'
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.set_content(template.read_text(encoding='utf-8'))
            # 手动控制响应顺序，让已经取消的请求也能返回，覆盖结果过期的情况。
            page.evaluate("""() => {
                window.replies = [];
                window.fetch = () => new Promise(resolve => {
                    replies.push(() => resolve({ok: true, json: async () => ({
                        is_valid: false, total_rows: 2, valid_rows: 1, error_count: 1,
                        warning_count: 0, pass_rate: 50, report_urls: {excel: '/old.xlsx'},
                        errors: [{row_number: 3, field: 'quantity', message: '用量不能为空'}]
                    })}));
                });
                renderTableRows([['A'], [], ['B']]);
            }""")
            submit = page.locator('#validateTableBtn')
            result = page.locator('#resultSection')
            submit.click()
            page.evaluate('replies[0]()')
            result.wait_for(state='visible')
            self.assertEqual(page.locator('.validation-cell').all_text_contents(),
                             ['校验通过', '待校验', '1. 用量不能为空'])
            self.assertEqual(page.locator('#bomTableBody tr:nth-child(3) .cell-error')
                             .get_attribute('data-field'), 'quantity')

            page.locator('#bomTableBody td').first.fill('C')
            self.assertFalse(result.is_visible())
            self.assertIsNone(page.locator('#downloadExcel').get_attribute('href'))
            submit.click()
            page.evaluate("renderTableRows([['D']])")
            submit.click()
            page.evaluate('replies[1]()')
            self.assertFalse(result.is_visible())
            self.assertTrue(submit.is_disabled())
            page.locator('#clearTableBtn').click()
            page.evaluate('replies[2]()')
            self.assertFalse(result.is_visible())
            self.assertEqual(page.locator('.validation-cell').inner_text(), '待校验')
            browser.close()
