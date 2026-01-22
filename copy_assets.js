const fs = require('fs');
const path = require('path');

const file = {
    src: 'C:\\Users\\dhanu\\.gemini\\antigravity\\brain\\3d9aed2d-6e65-43c5-a964-b99bbc72c9f5\\edu_trac_gate_1767626528472.png',
    dest: 'Landing page/public/edu_trac_gate.png'
};

const destDir = path.dirname(file.dest);
if (!fs.existsSync(destDir)) {
    fs.mkdirSync(destDir, { recursive: true });
}

try {
    fs.copyFileSync(file.src, file.dest);
    console.log(`SUCCESS: Copied to ${file.dest}`);
} catch (e) {
    console.error(`ERROR: Could not copy file:`, e);
}
