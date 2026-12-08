import pytest

from mathwalk import solve
from mathwalk.latex_input import latex_to_text as f
from mathwalk.parser import ParseError


@pytest.mark.parametrize("tex, text", [
    (r"2x+3=11", "2x+3 = 11"),
    (r"\frac{x^2}{x+1}=3", "x^2/(x+1) = 3"),
    (r"\frac{1}{2x}", "1/(2x)"),
    (r"\frac{1}{2}x+\frac{1}{3}=5", "(1/2)*x+1/3 = 5"),
    (r"x^{12}", "x^12"),
    (r"e^{-x}=2", "e^(-x) = 2"),
    (r"x^{\frac{1}{2}}=3", "x^(1/2) = 3"),
    (r"\sqrt{x+6}=x", "sqrt(x+6) = x"),
    (r"\sqrt[3]{x}=2", "root(x, 3) = 2"),
    (r"\left|x-2\right|=5", "|x-2| = 5"),
    (r"\left|\left|x\right|-1\right|=2", "abs(|x|-1) = 2"),
    (r"\left(x+1\right)\left(x-1\right)=0", "(x+1)*(x-1) = 0"),
    (r"3\left(x-1\right)", "3(x-1)"),
    (r"xy", "x*y"),
    (r"2\pi x", "2*pi*x"),
    (r"\theta+1=3", "theta+1 = 3"),
    (r"x\le3", "x <= 3"),
    (r"x\geq 3", "x >= 3"),
    (r"x<=3", "x <= 3"),
    (r"5!", "5!"),
    (r"\sin\left(x\right)=\frac{1}{2}", "sin(x) = 1/2"),
    (r"\sin x=\frac12", "sin(x) = 1/2"),
    (r"\sin x\cos x", "sin(x)*cos(x)"),
    (r"\sin^2\left(x\right)=1", "sin(x)^2 = 1"),
    (r"\sin^{-1}\left(x\right)", "arcsin(x)"),
    (r"\ln\left(x\right)+\ln\left(x-3\right)=1", "ln(x)+ln(x-3) = 1"),
    (r"\log_{2}\left(x\right)=3", "log(x, 2) = 3"),
    (r"\frac{d}{dx}\left(x^2\sin x\right)", "d/dx (x^2*sin(x))"),
    (r"\frac{\differentialD^2}{\differentialD x^2}x^3", "d^2/dx^2 x^3"),
    (r"\int_{0}^{1}x^2\,dx", "∫_{0}^{1} x^2 dx"),
    (r"\int x\sin x\,\mathrm{d}x", "∫ x*sin(x) dx"),
    (r"\lim_{x\to0}\frac{\sin x}{x}", "lim x->0 sin(x)/x"),
    (r"\lim_{x\to0^{+}}\frac{1}{x}", "lim x->0^+ 1/x"),
    (r"\lim_{x\to\infty}\frac{1}{x}", "lim x->oo 1/x"),
    (r"x+y=5\\x-y=1", "x+y = 5, x-y = 1"),
    (r"\begin{cases}x+y=5\\x-y=1\end{cases}", "x+y = 5, x-y = 1"),
    (r"1.5+2.25", "1.5+2.25"),
])
def test_editor_latex_becomes_plain_text(tex, text):
    assert f(tex) == text


@pytest.mark.parametrize("tex, plain", [
    (r"\frac{x^2}{x+1}=3", "x^2/(x+1)=3"),
    (r"\frac{1}{2}x+\frac{1}{3}=5", "x/2+1/3=5"),
    (r"\sqrt{x+6}=x", "sqrt(x+6)=x"),
    (r"\frac{d}{dx}\left(x^2\sin x\right)", "d/dx x^2*sin(x)"),
    (r"\int_{0}^{1}x^2\,dx", "integrate x^2 from 0 to 1"),
    (r"\lim_{x\to0}\frac{\sin x}{x}", "lim x->0 sin(x)/x"),
    (r"\frac{x+1}{x-1}\ge0", "(x+1)/(x-1)>=0"),
    (r"x+y=5\\x-y=1", "x+y=5, x-y=1"),
    (r"e^{}\left(i\pi\right)+1=0", "e^(i*pi)+1=0"),
])
def test_converted_text_solves_like_the_typed_problem(tex, plain):
    assert solve(f(tex)).answer == solve(plain).answer


@pytest.mark.parametrize("tex, msg", [
    (r"x\ne1", "not equal"),
    (r"x\pm1", "two equations"),
    (r"\placeholder{}=3", "empty box"),
    (r"\sin 2x=0", "brackets"),
    (r"\sin x^2", "brackets"),
    (r"\text{solve}", "words"),
    (r"\imaginaryI+1", "real only"),
    (r"x^{}+1=0", "exponent is empty"),
    (r"x^{}|x|", "exponent is empty"),
    (r"\frac{}{2}", "numerator is empty"),
    (r"\frac{1}{}", "denominator is empty"),
    (r"\sqrt{}", "root is empty"),
    (r"x^2\frac{d}{dx}", "come first"),
    (r"\int_0 x\,dx", "both limits"),
    (r"\left[x\right]", "round brackets"),
    (r"\left(x+1", "brackets"),
    (r"x+1)", "brackets"),
    (r"x_1", "Subscripts"),
    (r"\sum x", r"\\sum is not supported"),
    (r"\mathbf{x}+1=3", r"\\mathbf is not supported"),
    (r"", "Type a problem"),
    (r"1.2.3", "not a number"),
    ("{" * 2000 + "x" + "}" * 2000, "nested"),
])
def test_what_cannot_be_read_says_why(tex, msg):
    with pytest.raises(ParseError, match=msg):
        f(tex)
