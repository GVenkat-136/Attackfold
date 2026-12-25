import { CheckboxList, CheckboxListItem } from "@astryxdesign/core/CheckboxList";
import { Selector } from "@astryxdesign/core/Selector";
import { TextInput } from "@astryxdesign/core/TextInput";

import type { Category, CategoryInfo, Environment, Exposure, ScanType, TargetRequest } from "../../types/api";
import { useResource } from "../api/useResource";
import { ChoiceCards } from "../scopes/ChoiceCards";
import {
  ENVIRONMENT_NAMES,
  EXPOSURE_NAMES,
  KIND_SCANS,
  PLATFORM_OPTIONS,
  SCAN_NAMES,
} from "./assetOptions";
import { BranchPicker } from "./BranchPicker";
import { availableScans } from "./capabilities";
import { RepositoryPicker } from "./RepositoryPicker";
import { ADDRESS_LABELS, KIND_OF_TYPE } from "./targetOptions";

type Props = {
  scopeId: string;
  category: Category;
  value: TargetRequest;
  onChange: (target: TargetRequest) => void;
};

const SCAN_HELP: Record<ScanType, string> = {
  secrets: "Keys and passwords left in code.",
  dependencies: "Libraries with known flaws.",
  code: "Unsafe patterns in your code.",
  containers_sbom: "A list of what your software contains.",
  dynamic: "Tests the running system.",
  mobile_analysis: "Checks the built app.",
  infrastructure: "Checks cloud account settings.",
  red_teaming: "Tries to misuse the model.",
};
/** Only the entries for these scan types, in this order. */
const pick = <T,>(all: Record<ScanType, T>, types: ScanType[]) =>
  Object.fromEntries(types.map((type) => [type, all[type]])) as Record<ScanType, T>;

const options = (names: Record<string, string>) =>
  Object.entries(names).map(([value, label]) => ({ value, label }));

/** The fields for one target. Only what fits its type is shown. */
export function TargetForm({ scopeId, category, value, onChange }: Props) {
  const categories = useResource<CategoryInfo[]>("/api/v1/asset-categories");
  const set = (changes: Partial<TargetRequest>) => onChange({ ...value, ...changes });
  const kind = KIND_OF_TYPE[value.type];
  const isSource = value.type === "repository";
  const platforms = PLATFORM_OPTIONS[kind];
  // Unknown until loaded, and nothing is claimed either way until then.
  const available = categories.result?.ok
    ? availableScans(categories.result.data, category, isSource)
    : null;

  const scanHelp = Object.fromEntries(
    Object.entries(SCAN_HELP).map(([type, help]) => [
      type,
      available && !available.includes(type as ScanType) ? `${help} Not available yet.` : help,
    ]),
  ) as Record<ScanType, string>;

  const component = (
    <TextInput
      label="Component"
      isOptional
      description="The part of the Asset this belongs to, such as Admin Portal."
      value={value.component}
      onChange={(component) => set({ component })}
    />
  );

  return (
    <div className="grid w-full items-start gap-x-10 gap-y-4 lg:grid-cols-2">
      <div className="flex min-w-0 flex-col gap-4">
        {isSource && (
          <RepositoryPicker
            scopeId={scopeId}
            value={value.address}
            onPick={(address) => set({ address, branch: null })}
          />
        )}
        {platforms && (
          <Selector
            label={value.type === "mobile_build" ? "Platform" : "Provider"}
            options={platforms}
            value={value.platform ?? undefined}
            onChange={(platform) => set({ platform: platform ?? null })}
          />
        )}
        <TextInput
          label={ADDRESS_LABELS[value.type]}
          description="Do not include passwords, tokens or keys."
          value={value.address}
          // Another repository has other branches.
          onChange={(address) => set({ address, branch: null })}
        />
        {isSource && (
          <BranchPicker
            scopeId={scopeId}
            url={value.address}
            value={value.branch}
            onChange={(branch) => set({ branch })}
          />
        )}
        <div className="grid gap-4 sm:grid-cols-2">
          <Selector
            label="Environment"
            description={isSource ? "Where this code is deployed." : undefined}
            placeholder="Not set"
            hasClear
            options={options(ENVIRONMENT_NAMES)}
            value={value.environment}
            onChange={(environment) => set({ environment: environment as Environment | null })}
          />
          {!isSource && (
            <Selector
              label="Exposure"
              placeholder="Not set"
              hasClear
              options={options(EXPOSURE_NAMES)}
              value={value.exposure}
              onChange={(exposure) => set({ exposure: exposure as Exposure | null })}
            />
          )}
        </div>
        {isSource && component}
      </div>
      <div className="flex min-w-0 flex-col gap-4">
        <ChoiceCards
          multiple
          label="Scan Types"
          names={pick(SCAN_NAMES, KIND_SCANS[kind])}
          help={pick(scanHelp, KIND_SCANS[kind])}
          columns={KIND_SCANS[kind].length > 1 ? 2 : 1}
          value={value.scan_types}
          onChange={(scan_types) => set({ scan_types })}
        />
        {value.scan_types.includes("secrets") && (
          <CheckboxList
            label="Live Secret Checks"
            description="Signs in to the provider with each found secret to see whether it still works. The provider may log it."
            value={value.verify_secrets ? ["verify"] : []}
            onChange={(values) => set({ verify_secrets: values.length > 0 })}
          >
            <CheckboxListItem value="verify" label="Check Whether Found Secrets Still Work" />
          </CheckboxList>
        )}
        {/* A live target has one scan, so this sits here to even the columns. */}
        {!isSource && component}
      </div>
    </div>
  );
}
