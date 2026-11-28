# `equicast-cli`

Example command line tool built on <span style="font-weight: bold">equicast_package</span>.

**Usage**:

```console
$ equicast-cli [OPTIONS] COMMAND [ARGS]...
```

**Options**:

* `-V, --version`: Show the version and exit.
* `-v, --verbose`: Show extra detail.  [env var: EQUICAST_CLI_VERBOSE]
* `-q, --quiet`: Only show errors.  [env var: EQUICAST_CLI_QUIET]
* `--no-color`: Disable colored output.  [env var: EQUICAST_CLI_NO_COLOR]
* `--install-completion`: Install completion for the current shell.
* `--show-completion`: Show completion for the current shell, to copy it or customize the installation.
* `--help`: Show this message and exit.

**Commands**:

* `hello`: Print a greeting.
* `info`: Show version and environment details.

## `equicast-cli hello`

Print a greeting.

**Usage**:

```console
$ equicast-cli hello [OPTIONS] [name]
```

**Arguments**:

* `name`: Who to greet.  [default: world]

**Options**:

* `--json`: Output as JSON.
* `--help`: Show this message and exit.

## `equicast-cli info`

Show version and environment details.

**Usage**:

```console
$ equicast-cli info [OPTIONS]
```

**Options**:

* `--json`: Output as JSON.
* `--help`: Show this message and exit.
