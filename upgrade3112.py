"""Remove only unchanged retired distribution files from a 3.11.1 install."""
from pathlib import Path
import hashlib

RETIRED = {
    'CRUISE.txt': '6be5762e62a3f4ae15d42e9e7f8a9864d3b9d3d2361e26297d95c4ea8a943bb2',
    'MODES.txt': '454cca1dbf580b7c21012e98b90c5375e741d506fe73d985c88d9ef050b58eaf',
    'alignment.py': 'cce7d5a54978133bb138027da4a1c1482d523a67d459e6474fe2b0514f4ad1fb',
    'axes.py': '94e872019fc2a6cdbe00b3cd8face8aa950bda701c75515f1e82ae2715aef18d',
    'axis_link.py': 'fdf4c2267fe116e6051bf8e7d640cff539b606ce6677395ccfda61014010ed1a',
    'axis_panel.py': 'c4fbddeeeef8a1e944cec459d3ef229042fe4327a839ec220988e20524c0449b',
    'cruise-default.json': '48d03375a5a4e629c63ed23eb58999d2813c104357166fd2d86ac00e2a56c347',
    'cruise.py': '3bdfad6ab3af657c67bc4edbd6a675b9e2c2434f6bfe7cf0636e70dd4d0f7185',
    'cruise_io.py': '69fdc707b54e7b89c683427c2a553951ef431e03e2f727c565c2d61950c2b1f0',
    'cruise_sim.py': '1fdd027cf3e1a321e2cca63d787fbba73e74b10e8813b5a465d44ad1e174fff4',
    'digital.py': '02e28793fb38c30b3749ac7e0ff8dae41cc1683b67c669eb57ce69aba03dbd82',
    'mixed.py': '96734cf386999c41c09ad778f44f1a545667e9d377b84689a321e70d71d9d2b2',
    'modes.py': 'a23963bb693551ec72a3432f0e0c0535531f00a1a49198cbd88757bb9d8ed7f8',
    'readback.py': '56ef5f39e73ba854a052b720245152b2ca04f4b682d00169d1bf5362d60420d9',
    'response350.py': 'b1ef019788d7aeb2750ba437151a0ac71393bdb847c077db20216509a5f12622',
    'route352.js': 'c07ebea131a3618882664be7c9bed4884b81a9f5237658ae01d13ab6a2977504',
    'shortcuts.py': '5744497ba440385abadcbfcfff776fc4973522d7fbb5fc409f94975537f16ca1',
    'terminal_flight.py': 'ed336fb773db1c459a9c938319368fd94e2bf40eca242327dbddda537aca8ac2',
    'tools33.js': '96a11bb18fdc79c82b36a0a85c0de7ca8835a62d554ffd5f0ea68c4dea04192d',
    'test_alignment.py': '8e33a9dae6d52bd1301e555c2e3d0f7f61301c0682c676a118b35e69d80ffb18',
    'test_axes.py': 'cd9890037e0fc75961b3d21ca1a21fc6831ae35772a6b35d2cdcc74c1bafa7b1',
    'test_binding.py': 'a5f77074725d62c05c850a2542f3e42bc6e77589981a29b10fd27c60a18593dc',
    'test_cruise.py': 'a68b17a96ab15afa5e7fa4cdd4d447ab2b44c7e5e4b6fdf6f5f00ae1da9ea338',
    'test_digital.py': 'aadea4ce6e7786a9d846e886723b1f3e565e9b982ea8192c90b1d5f8f42464d8',
    'test_mixed.py': 'c3e10a176f81c5b698a91fc1d5f84dd309b1f19e253a74ccb926f0a411e8c9d8',
    'test_response350.py': 'd2d83c4d9ebde730350b0302a34fb77504dab0a838acfff19e5fa7893234d01b',
    'test_route352.js': '305c55396778526a28dcbad792f30b90f3ebed349fc78bf544825654ee6e792d',
    'test_route352.py': 'b7f1d2ddff1528963d9843d30494990f1b191884601b4655ca726cbba0641cfa',
    'test_terminal.py': '9a92f5c92a784a679f2962e3d78577dcf8438c223a3ba6b5a23eaee277323136',
}

def cleanup(root):
    for name, digest in RETIRED.items():
        path = root / name
        if not path.is_file() or path.is_symlink():
            continue
        try:
            if hashlib.sha256(path.read_bytes()).hexdigest() == digest:
                path.unlink()
            else:
                print("Preserved modified file", name)
        except OSError as error:
            print("Inactive file retained", name, error)

if __name__ == '__main__':
    cleanup(Path(__file__).resolve().parent)
