import * as fs from "fs";
import * as path from "path";
import type { SystemProbeRecord } from "system_probe_ts_module";

// The `@Cultivar - Ecosystem` shape: <grove-folder-root>/Cultivar/Instances/<X>/
// Every `@Cultivar` is a peer under `Cultivar/Instances/`. The extension
// always operates over the whole `@Cultivar - Ecosystem` of one `@Grove`
// (Probe's default no-arg walk), so there is no privileged "anchor" —
// `cultivarRoots` is the full `@Cultivar - Ecosystem`, keyed by `@Cultivar - Name`.

const CULTIVAR_INSTANCES_REL = "Cultivar/Instances";

export interface CultivarDiscovery {
	groveFolderRoot: string;
	cultivarRoots: Map<string, string>;
}

// The nearest wins, so a file in a `@Work Grove` nested at `.worktrees/<name>/`
// finds that `@Work Grove`, never the `@Grove - Primary` `@Folder` around it.
export async function findGroveFolderRoot(filePath: string): Promise<string | undefined> {
	let dir = path.dirname(path.resolve(filePath));
	// A file whose folder is gone, such as one in a removed `@Work Grove`, would
	// otherwise walk up into the `@Grove` `@Folder` that held it.
	if (!(await dirExists(dir))) {
		return undefined;
	}
	for (;;) {
		if (await dirExists(path.join(dir, CULTIVAR_INSTANCES_REL))) {
			return dir;
		}
		const parent = path.dirname(dir);
		if (parent === dir) {
			return undefined;
		}
		dir = parent;
	}
}

export async function discoverCultivar(root: string): Promise<CultivarDiscovery | undefined> {
	// Everything downstream joins onto `groveFolderRoot` and also runs with it
	// as the working directory, so a relative root would resolve twice.
	const groveFolderRoot = path.resolve(root);
	const cultivarsRoot = path.join(groveFolderRoot, CULTIVAR_INSTANCES_REL);
	if (!(await dirExists(cultivarsRoot))) {
		return undefined;
	}
	const cultivarRoots = await collectPeerCultivars(cultivarsRoot);
	if (cultivarRoots.size === 0) {
		return undefined;
	}
	return { groveFolderRoot, cultivarRoots };
}

async function collectPeerCultivars(cultivarsRoot: string): Promise<Map<string, string>> {
	const map = new Map<string, string>();
	let entries: fs.Dirent[];
	try {
		entries = await fs.promises.readdir(cultivarsRoot, { withFileTypes: true });
	} catch {
		return map;
	}
	for (const entry of entries) {
		if (!entry.isDirectory() || entry.name.startsWith(".")) {
			continue;
		}
		const cultivarName = entry.name;
		const cultivarRoot = path.join(cultivarsRoot, cultivarName);
		if (await dirExists(cultivarRoot)) {
			map.set(cultivarName, cultivarRoot);
		}
	}
	return map;
}

// A `@Work Grove` nested inside a `@Grove - Primary` `@Folder` sits outside its
// `Cultivar/` tree, so exactly one root claims any path.
export function isInCultivarTree(filePath: string, { groveFolderRoot }: { groveFolderRoot: string }): boolean {
	const rel = path.relative(groveFolderRoot, filePath);
	return rel.startsWith(`Cultivar${path.sep}`);
}

export function resolveSystemProbeRecordPath(
	systemProbeRecord: Pick<SystemProbeRecord, "path">,
	{ discovery }: { discovery: CultivarDiscovery },
): string {
	return path.join(discovery.groveFolderRoot, systemProbeRecord.path);
}

async function dirExists(p: string): Promise<boolean> {
	try {
		const stat = await fs.promises.stat(p);
		return stat.isDirectory();
	} catch {
		return false;
	}
}
