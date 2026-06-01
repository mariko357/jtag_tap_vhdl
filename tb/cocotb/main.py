from jtag import *
from jtag.nav import navigate
from jtag.states import *


def main():
    print(navigate(JTAGState.CAPTURE_DR, JTAGState.CAPTURE_IR))


if __name__ == "__main__":
    main()
