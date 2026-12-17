FROM prairielearn/prairielearn

RUN dnf install -y texlive-circuitikz texlive-dvisvgm \
    && dnf clean all \
    && latex --version \
    && dvisvgm --version \
    && kpsewhich circuitikz.sty