const fs = require('fs');
const path = require('path');

const srcDir = 'C:\\Users\\win 10\\.gemini\\antigravity\\brain\\a5e14af2-c0ad-4715-8deb-89f52cd2058e';
const destDir = 'c:\\Users\\win 10\\OneDrive\\Desktop\\Edu_Trac-frontend\\Landing page\\public\\logos';

const files = [
    { src: 'google_pay_logo_1768903644131.png', dest: 'gpay.png' },
    { src: 'phonepe_logo_1768903667019.png', dest: 'phonepe.png' },
    { src: 'paytm_logo_1768903686262.png', dest: 'paytm.png' }
];

if (!fs.existsSync(destDir)) {
    fs.mkdirSync(destDir, { recursive: true });
}

files.forEach(f => {
    const srcPath = path.join(srcDir, f.src);
    const destPath = path.join(destDir, f.dest);
    try {
        fs.copyFileSync(srcPath, destPath);
        console.log(`Copied ${srcPath} to ${destPath}`);
    } catch (err) {
        console.error(`Error copying ${f.src}: ${err.message}`);
    }
});
