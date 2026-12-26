# Shared by every chapter's run.sh. Not meant to be run on its own.
#
#   run <name> <command ...>
#
# runs the command, shows what it prints, and keeps a copy in
# results/<machine>/<chapter>/<name>.txt. The book shows those copies, so the output printed
# on its pages is the output of a real run.

TAG=$(uv run python -m ias --tag)

run() {
    local name=$1
    shift
    mkdir -p "results/$TAG/$CHAPTER"
    echo
    echo "\$ $*"
    "$@" | tee "results/$TAG/$CHAPTER/$name.txt"
}
