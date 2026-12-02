"use strict";

const os = require("os");
const path = require("path");
const fs = require("fs");

function resolveModule(moduleName) {
  const searchPaths = [
    process.env.PRESSCRAFT_NODE_MODULES ? path.resolve(process.env.PRESSCRAFT_NODE_MODULES, moduleName) : null,
    path.resolve(__dirname, "../../node_modules", moduleName),
    path.resolve(__dirname, "../../../../node_modules", moduleName),
    path.join(os.homedir(), ".presscraft", "node_modules", moduleName)
  ].filter(Boolean);

  for (const p of searchPaths) {
    if (fs.existsSync(p)) {
      return require(p);
    }
  }
  return require(moduleName);
}

const puppeteer = resolveModule("puppeteer");

function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

async function printToPdf(htmlContent, outputPath, options = {}) {
  const browser = await puppeteer.launch({
    headless: "new",
    args: [
      "--no-sandbox",
      "--disable-setuid-sandbox",
      "--font-render-hinting=none",
      "--disable-font-subpixel-positioning"
    ]
  });

  try {
    const page = await browser.newPage();

    // High-DPI viewport setup
    await page.setViewport({
      width: options.landscape ? 1754 : 1240,
      height: options.landscape ? 1240 : 1754,
      deviceScaleFactor: 2
    });

    // Set document content
    await page.setContent(htmlContent, {
      waitUntil: ["domcontentloaded"],
      timeout: 60000
    });

    // Ensure all web fonts are loaded with bounded race to prevent hanging when offline
    try {
      await Promise.race([
        page.evaluateHandle("document.fonts.ready"),
        new Promise((resolve) => setTimeout(resolve, 3000))
      ]);
    } catch {
      // Graceful fallback to system fonts
    }

    const waitTime = typeof options.wait === "number" ? options.wait : 600;
    if (waitTime > 0) {
      await new Promise((resolve) => setTimeout(resolve, waitTime));
    }

    // Configure margins
    let margin = {
      top: "18mm",
      right: "16mm",
      bottom: "20mm",
      left: "16mm"
    };

    if (typeof options.margin === "string") {
      margin = {
        top: options.margin,
        right: options.margin,
        bottom: options.margin,
        left: options.margin
      };
    } else if (typeof options.margin === "object" && options.margin !== null) {
      margin = Object.assign(margin, options.margin);
    }

    const showHeaderFooter = options.headerFooter !== false;
    const docTitle = options.title ? escapeHtml(options.title) : "";
    const docAuthor = options.author ? escapeHtml(options.author) : "";

    const headerTemplate = options.headerTemplate || `
      <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; font-size: 8pt; width: 100%; display: flex; justify-content: space-between; padding: 0 16mm; color: #888888; box-sizing: border-box;">
        <span>${docTitle}</span>
        <span></span>
      </div>
    `;

    const footerTemplate = options.footerTemplate || `
      <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; font-size: 8pt; width: 100%; display: flex; justify-content: space-between; padding: 0 16mm; color: #888888; box-sizing: border-box;">
        <span>${docAuthor}</span>
        <span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span>
      </div>
    `;

    const pdfOptions = {
      path: outputPath,
      format: options.format || "A4",
      landscape: Boolean(options.landscape),
      printBackground: true,
      scale: 1.0, // Strict scale 1.0, never shrink
      preferCSSPageSize: true,
      displayHeaderFooter: showHeaderFooter,
      headerTemplate: showHeaderFooter ? headerTemplate : "<div></div>",
      footerTemplate: showHeaderFooter ? footerTemplate : "<div></div>",
      margin
    };

    await page.pdf(pdfOptions);

    const stats = fs.statSync(outputPath);
    let pageCount = 1;
    try {
      const pdfBuffer = fs.readFileSync(outputPath, "latin1");
      const pageMatches = pdfBuffer.match(/\/Type\s*\/Page\b/g);
      if (pageMatches) {
        pageCount = pageMatches.length;
      }
    } catch {
      // Fallback
    }

    return {
      success: true,
      outputPath: path.resolve(outputPath),
      bytes: stats.size,
      pages: pageCount
    };
  } finally {
    await browser.close();
  }
}

module.exports = {
  printToPdf
};
