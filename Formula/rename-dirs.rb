class RenameDirs < Formula
  desc "Review and approve batch file renames in the terminal"
  homepage "https://github.com/rchtgpt/rename-dirs"
  url "https://github.com/rchtgpt/rename-dirs/releases/download/v3.1.1/rename-dirs-3.1.1.tar.gz"
  sha256 "a457e80528453c73edd49e8b436dc37f641b1efcfc7fe480ce66edcb2fbcd2cb"
  license "MIT"

  depends_on "python@3.13"

  def install
    python = Formula["python@3.13"].opt_bin/"python3.13"
    system python, "-m", "venv", "--without-pip", libexec
    (libexec/"lib/python3.13/site-packages").install "rename_dirs"
    (bin/"rename-dirs").write <<~SH
      #!/bin/sh
      exec "#{libexec}/bin/python3.13" -I -m rename_dirs "$@"
    SH
  end

  test do
    assert_match "review", shell_output("#{bin}/rename-dirs --help")
    assert_match "No changes made", shell_output("HOME=#{testpath} #{bin}/rename-dirs scan")
  end
end
