import { createElement } from "react";
import imageExternal from "next/dist/shared/lib/image-external.js";

import imageLoader from "../../.test-build/lib/images/loader.js";

export default function Image(props) {
  return createElement(imageExternal.default, { loader: imageLoader, ...props });
}
