/*
 * Original: https://github.com/LuniZunie/WikiShield-App/blob/main/src/wikishield/lang/en.wikipedia.org/welcomes.js
 * Author: LuniZunie et al.
 * License: MIT
 */
const welcomes = {
    "Auto": {
        title: "Auto",
        template: user => { }
    },
    "Default": {
        title: "Default",
        template: "Welcome",
        sign: true
    },
};

welcomes["Auto"].template = user => {
    return "Default";
};