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