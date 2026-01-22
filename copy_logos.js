const fs = require('fs');
const path = require('path');

const logos = [
    { src: 'C:\\Users\\win 10\\.gemini\\antigravity\\brain\\a5e14af2-c0ad-4715-8deb-89f52cd2058e\\google_pay_logo_1768903644131.png', dest: 'Landing page/public/logos/gpay.png' },
    { src: 'C:\\Users\\win 10\\.gemini\\antigravity\\brain\\a5e14af2-c0ad-4715-8deb-89f52cd2058e\\phonepe_logo_1768903667019.png', dest: 'Landing page/public/logos/phonepe.png' },
    { src: 'C:\\Users\\win 10\\.gemini\\antigravity\\brain\\a5e14af2-c0ad-4715-8deb-89f52cd2058e\\paytm_logo_1768903686262.png', dest: 'Landing page/public/logos/paytm.png' }
];

logos.forEach(logo => {
    try {
        const destPath = path.resolve(__dirname, logo.dest);
        const destDir = path.dirname(destPath);
        if (!fs.existsSync(destDir)) {
            fs.mkdirSync(destDir, { recursive: true });
        }
        fs.copyFileSync(logo.src, destPath);
        console.log(`Successfully copied ${logo.src} to ${destPath}`);
    } catch (err) {
        console.error(`Failed to copy ${logo.src}: ${err.message}`);
    }
});
